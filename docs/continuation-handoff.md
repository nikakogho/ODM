# Historical handoff — 23 October 2026

Start new work in the [project desk](../README.md). The notes below record earlier priorities. The [December review](evidence-review.md) explains what still applies.

**Latest user correction:** use a team-built route: user/friends' labour,
an available CNC machinist and selective sourcing/fabrication from China.
Read [the team build plan](team-build-plan-2026-10-23.md) first. The recalled
USD 2,000 end-to-end cost is a target to test against a real cash ledger, not
a confirmed estimate. Paid turnkey company/lab development is not the default.
Do not treat the earlier 18-channel fixture as the mandatory first purchase.

**Earlier bounded task complete; facility route no longer the default:** the user approved preparing a physical
experiment. Read the [contact/harness test plan](contact-fixture-test-plan-2026-10-23.md)
and [facility brief](contact-fixture-lab-brief-2026-10-23.md). A fixed-roller,
four-strap candidate passes separate-body static screening, including the
60–120 kg interval at fixed geometry. The next missing evidence is the real
fixture's load sharing, deformation, migration and stability. No physical
execution, component purchase or facility contact has occurred. Site rig and
fixture construction still require the facility's engineering. Do not treat
the historical statement below that there is no physical blocker as the
priority for this narrower experiment; do not resume N11 automatically.

**Superseded execution priority later on 23 October:** the user approved an
architecture-first assessment, then chose **contact-assisted climb first**
for **60–120 kg people**. They did not set a mass/cost ceiling. Read
[the new decision](contact-first-decision-2026-10-23.md) before following the
historical sequence below. Do not automatically resume the 73 kg free-suspension
frame or interpret a reduced pad-supported climb as feet-only motion. The
old S1/S2/S3 results and their failed/unimplemented gates remain unchanged.

## Earlier N11 instructions (parked)

The current work is **N11-S2: a physically defensible suspension/frame and its
local dynamics**. N11-S1 is complete only as a nominal static reference.
N11-S2 is not accepted. N11-S3, the continuous flexible-body mission, is not
implemented or run. There is **no human-only blocker yet**; design and software
work remain. Do not restart the project or treat the test count as completion.

Read, in this order:

1. This handoff.
2. [N11 execution record](n11-coupled-suspension.md): results, failed alternatives,
   assumptions and the immediate repair sequence.
3. [N-programme ledger](n-programme-progress.md): integration boundaries and history.
4. [Approved master roadmap](big-picture-roadmap-2026-09-24.md), especially
   wasteful work, feasibility decisions and N01–N22 acceptance gates.
5. [Engineering-first reset](engineering-model-reset.md): output-based fidelity
   and bounded investigations. Old R-series failures remain failures, not renamed passes.
6. [Parts](parts.md) for the bought/provisional inventory; user confirmed the
   Flipsky 63100 140 KV. The design must cover a 120 kg person, separately from
   equipment mass. Other components and harness/layout choices remain changeable.

## Git and scope

- The implementation checkpoints are `792a76d1` (S1), `a8e8eba5` (S2 failures
  and S3 admission), and `10aeefb9` (connected frame/six-branch repair).
- Before this handoff, the local integration branch was `master` at
  `10aeefb9`. No `main` branch or Git remote existed. The requested `main`
  is being created from that complete history plus this handoff commit;
  `master` is retained, not overwritten or deleted. Nothing is pushed.
- Several historical experiment worktrees exist. Do not merge every old
  experiment branch or remove worktrees as part of continuing N11.
- Untracked `tmp/`, older source-page/figure exports and the superseded
  `work/n11-connected-figure-v1/` preview are deliberately outside this handoff
  commit. The selected figure is v2. Preserve unrelated local files.
- `work/` contains **tracked executable source and evidence**, not just scratch
  outputs. Do not clean or delete it wholesale.
- Simulation authorization is not permission to buy parts, contact suppliers,
  fabricate, launch projectiles, lift a person, or conduct physical trials.

## What we have and what it establishes

| Work | Current evidence | Limit |
| --- | --- | --- |
| Coupled suspension equilibrium | Person pose, support bending and finite-guide tangent balance solved together | Small-strain beams; rigid person; no fitted harness/contact pressure |
| Connected replacement frame | Four 50 x 50 x 3 mm hollow members replace the old bars; owned material mass and inertia | Ideal member junctions; single core connection remains conditional |
| Six-branch comparison | Original branches 4 and 7 (zero-based) removed explicitly; other strap rest lengths retained | This is a new topology, not a retroactive pass of the eight-taut-strap design |
| Nominal candidate | Static/clearance gates pass; 10.51–480.43 N strap loads; maximum displacement 20.72 mm | Not strength, fatigue, fit, impact or manufacturing qualification |
| Floating reference | 84 coordinates: carrier 6, person 6, elastic support 72; neither body world-clamped | Fixed world cable anchor, locked spool length, guide frozen relative to carrier |
| Short nonlinear releases | Two 0.2 s cases, each at 0.5/0.25 ms; exact restart replay; energy residual below 8e-7 J | Velocity-refinement gates fail; not long-duration stability |
| Geometry review | Saved 50 ms samples clear the deformed-envelope screen | Not continuous collision qualification; intended joints excluded |
| Mission admission | S3 rejects missing physical interface, convergence and flexible-state runtime ownership | Running the admission script is not running or completing S3 |

The inventory is **73.135 kg before detailing the new core mount**. The mount
must transmit about **1.28 kN and 657 Nm** in the nominal case. Its assumed
1e7 N/m translational and 1e5 Nm/rad rotational stiffnesses are not supplied
by a designed or rated bracket. There is no selected cheap/light wearable
assembly and no measured/calibrated whole-system validation.

The old frame's generous stiffness screen was only about 9,109 Nm/rad, not
the 1e6 Nm/rad used in the earlier diagnostic. Do not restore that assumption.

Latest six-branch normal/tight differences:

- Material-point velocities: 0.001447 m/s sideways, 0.001527 m/s roll;
  acceptance limit 0.001 m/s. Raw generalized rates also fail their 0.001 gate.
- Positions: below 2.7 micrometres; strap forces: below 0.22 N.
- Carrier/person velocity differences: below 0.000066 m/s. Thus the failed
  full-state gate is not by itself evidence of unstable human motion.
- Sideways keeps six straps taut; roll temporarily slackens one. Straps cannot
  push. SDIRK numerical damping is not physical structural damping.

## Exact current inputs, evidence and code

Paths below are repository-relative. Use committed files, not a remembered
browser state or an arbitrary similarly named older receipt.

- Candidate: `work/n11-connected-frame-six-v1/50x3-left_front-six/`
  (`input.json`, `design.json`, `summary.json`).
- Dynamics: `work/n11-connected-six-release-v1/` (both step sizes, both cases,
  full saved states, physical outputs and source hashes).
- Modes: `work/n11-connected-six-modes-v1/summary.json`.
- Geometry: `work/n11-connected-six-geometry-v1/summary.json`.
- Admission: `work/n11-s3-admission-v2/summary.json` — `admitted: false`.
- Selected static figure: `work/n11-connected-figure-v2/connected-frame.png`.
  It shows world orientation and unexaggerated deflection, not mission motion.
- Regression before handoff: `work/n11-s2-repair-tests-v2/`: 68 selected tests,
  no failures/skips, unchanged producing sources. See the fresh handoff receipt
  below before calling this a current verification. Neither is a full repo suite.
- Failed designs: `work/n11-connected-frame-v1/`,
  `work/n11-connected-frame-preload-v1/`, `work/n11-interfaces-v1/`.
- Numerical controls/failures: `work/n11-midpoint-release-v1/`,
  `work/n11-midpoint-release-v2/`, `work/n11-sdirk-release-v1/`,
  `work/n11-nonlinear-release-v1/execution.json`. The stopped Radau attempt has
  no accepted interval and must not be counted as a trajectory.

| Source | Responsibility |
| --- | --- |
| `work/n11_coupled_static.py` | Coupled static equations, beam mass/gravity, finite interfaces |
| `work/n11_coupled_clearance.py` | Deformed cubic centreline envelopes and explicit exclusions |
| `work/n11_connected_frame.py` | Inventory replacement, topology and declared pretension comparisons |
| `work/n11_frame_replacement_screen.py` | Necessary stiffness bound and undeformed material-overlap screen |
| `work/n11_floating_modes.py` | Floating local reference and mode diagnostics |
| `work/n11_floating_nonlinear.py` | Owned kinematics, inertia/bias, nonlinear force, damping heat |
| `work/n11_midpoint_release.py`, `work/n11_stiff_stepper.py` | Bounded release pairs, replay and convergence gates |
| `work/n11_release_geometry.py` | Source-matched saved-trajectory geometry review |
| `work/n11_s3_admission.py` | Reject incomplete mission prerequisites |
| `scripts/n04_model.py` and its existing runtime dependencies | Mission integration target, not yet an elastic-support runtime |

## Reproduce the checks

Use PowerShell from `C:\Users\nikak\source\repos\ODM`. The existing environment
is `.venv-r39-check/Scripts/python.exe`. No paid service is needed. All output
directories must be fresh; runners intentionally reject overwriting receipts.
Freeze producing source files while a campaign runs.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$py='.venv-r39-check/Scripts/python.exe'
$r=Get-Content work/n11-s2-repair-tests-v2/summary.json -Raw | ConvertFrom-Json
& $py scripts/run_selected_regression.py --tests $r.tests --additional-sources $r.additional_sources --output work/n11-next-regression-v1
```

For an unchanged-candidate diagnostic, not a full mission:

```powershell
& $py -m work.n11_connected_frame work/n11-light-sections-v1/50x3 --output work/n11-next-static-v1 --six-branch
& $py -m work.n11_midpoint_release work/n11-next-static-v1/50x3-left_front-six --output work/n11-next-release-v1 --method sdirk --kt 1e7 --kr 1e5
& $py -m work.n11_release_geometry work/n11-next-static-v1/50x3-left_front-six --releases work/n11-next-release-v1 --output work/n11-next-geometry-v1
& $py -m work.n11_s3_admission --output work/n11-next-admission-v1 --frame work/n11-next-static-v1/50x3-left_front-six/summary.json --release work/n11-next-release-v1/summary.json --geometry work/n11-next-geometry-v1/summary.json --input work/n11-next-static-v1/50x3-left_front-six/input.json
```

Read JSON `passed`/`admitted` fields: a campaign can exit normally while recording
a failed engineering case. The earlier release pairs took minutes for only
0.2 simulated seconds. Do not launch a long mission with this oracle blindly.
Source hashes describe the producing revision; historical receipts need not
match later helper edits. Do not rewrite old hashes or overwrite old results.

## Next work, in order

1. **N11-S2 interface design.** Replace the conditional core connection with an
   explicit candidate load path: material and geometry, mass/inertia ownership,
   occupied volume, stiffness and stress/load distribution. Include actual
   assumed joint behavior, not a zero-mass ideal clamp. Keep the old candidate
   as a control. Reconsider architecture if mass/complexity becomes unreasonable.
2. **N11-S2 numerical qualification.** Diagnose which modes/outputs cause the
   failed rate comparisons. Bound the investigation. If a structural reduction
   is justified, declare its output budgets before testing and verify forces,
   inertia, energy and reconstructed geometry against the unreduced reference.
   Do not silently discard modes, loosen gates after seeing results or call
   the original full-state comparison passed.
3. **N11-S2 candidate recheck.** Recompute equilibrium and test both timestep
   sizes, restarts, slack transitions, disturbances/faults and deformed clearance
   with the changed joint inventory. Keep numerical versus physical uncertainty
   separate. Commit the evidence and state exactly which gates passed or failed.
4. **N11-S3 runtime integration.** Extend the mission's actual owned state and
   restart contract to include the accepted flexible representation, forces,
   inertia/bias and energy. Test the join before claiming mission motion.
   Exporting only the new static pose into N04 drops 72 elastic coordinates;
   the current input contract correctly rejects `elastic_support`.
5. **N11-S3 continuous mission.** Only after its prerequisites pass, run a fresh
   launch/retrieve/stop/hold sequence without resetting into the static solution.
   Pair tolerances, retain fault/control cases, check loads/energy/geometry, and
   produce an understandable solver-backed visualization.

These do not close master N11 automatically. N09/N10 physical joins also remain
open. Preserve the roadmap's N12–N18 controls, integrated missions, envelope,
feasibility, verification, explorer and measurement-ready release obligations.
N19 is actual evidence acquisition; N20–N22 require calibration and held-out
physical validation. Do not claim a physical-world-only blocker before exhausting
the useful computer-side design/integration work.

## Handoff validation

This handoff changes documentation and branch organization, not physics.
The fresh selected regression is recorded in
`work/n11-handoff-tests-2026-10-23/summary.json` and `tests.log`.
It passed 68 tests with zero failures, errors, skips or expected failures;
producing sources were unchanged. Runtime was 112.68 seconds in the existing
Python 3.14.6 environment. This was not a rerun of the nonlinear campaigns.
Its result must be read independently of the retained failing release/admission
receipts; a passing regression must never be summarized as a passing S2/S3.

Suggested first instruction to a new thread: **Read this handoff, check Git and
the evidence, then continue N11-S2 interface design and bounded qualification.
Report and commit each meaningful checkpoint; keep S3 closed until its actual
prerequisites pass. Do not spend the session merely rerunning tighter old-frame
diagnostics.**
