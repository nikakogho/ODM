# Contact-assisted climb: architecture decision and first evidence

23 October 2026. User priority: **contact-assisted climbing first, for people
throughout 60–120 kg**. No equipment-weight or price ceiling was selected.

**Decision:** prioritize the actual wall-contact and harness load path. Park
the 73.135 kg free-suspension frame as the reference for the later suspended
case. Reuse the existing continuous supported-motion model for engineering
comparisons. Do not resume frame-mode, cable-mesh or pneumatic-thermal work
merely because those investigations have unfinished gates.

The fresh results establish a usable *conditional torso-pad-supported motion
baseline*. They do **not** select a complete wearable architecture or establish
feet-assisted climbing. None of the tested forward-pickup alternatives earned
admission to a mission. The next physical design question is now specific:
where can real contact forces act, and how do they pass through the harness
and separate person/equipment bodies?

## What changed, and what stayed fixed

The [prospective contract](contact-first-contract-2026-10-23.md) was written
before running the comparison. No underlying physics module was edited.
`scripts/contact_assisted_screen.py` reuses E02 initialization and E04
SplitWorld, adding an observer of every RK stage's actual contact wrench.
It records ground/brace forces, brace torques and wall centre of pressure.

All candidates use the same **66.743 kg carried-load subtotal**, read from
`work/n10-disconnect-package-v2/candidate.json`. This holds loading constant
and does not invent a lighter machine. It is not a mass or price gate.
Importantly, **only that mass subtotal transfers**: the runtime remains the
E04 16:1, 30 mm traction-capstan concept with its existing input-side holding
brake and assumed 40 N tail force. N10's winding hardware, geometry, inertia
tensor and launch history are not imported or validated by these runs.
Body mass distribution and inertia remain the declared E02 lumped reduction.
Thus this is a load-path comparison, not a mass-feasibility proof for E04.

Each mission starts from its own explicitly initialized, preattached state,
then advances ascent, stop and hold continuously, without a state reset.
It is a 0.5 m, roughly 0.15 m/s demonstration, not the full deployment/range
objective. The person mass is known to the model; uncertain weight estimates,
different anthropometry, gait, contact friction and fit are not validated.

## Geometry comparison

| Candidate | New evidence | Decision |
| --- | --- | --- |
| Existing N11 free-suspension frame, 73.135 kg before core mount | Historical S2 convergence/interface and S3 integration gaps unchanged | Preserve; not the critical path for this first objective |
| Original E04 pickup, common 66.743 kg carried load | Continuous pad-assisted motion passes at seven sampled person masses; zero ground/brace reactions | Keep as the reduced contact-supported reference, not as a feet-only design |
| Both pickups 100 mm forward | Initialization fails at 60 and 120 kg | Reject these parameterizations; do not start missions from an unsettled state |
| Both pickups 100 mm forward and 100 mm higher | Initialization fails at 60 and 120 kg | Same decision |
| Both pickups 75 mm forward, chosen by a subsequent static screen | Static whole-body wrench is feasible, but articulated initialization fails at both endpoints | Stop pickup-only tuning; the static result cannot substitute for posture/contact dynamics |

The independent Cartesian statics calculation evaluated **1,281 coordinates**:
61 integer person masses and 21 forward offsets. Under its fixed initial pose
and zero vertical wall-friction assumption, 65–80 mm offsets put the required
contact inside both the declared foot region and the existing pad's reach.
The 75 mm case's failure to settle demonstrates why this necessary calculation
cannot admit the full articulated model. It does not prove that all forward
routing or all human postures are impossible. No tighter initialization solver,
changed tolerance or prescribed body trajectory was used to force a pass.

The foot-region screen (0.40–1.10 m below whole-system COM) is a declared
geometric hypothesis, not an anatomical rating. The actual legacy wall model
chooses a bounded centre of pressure to regulate attitude; it is **not a
passive fitted pad, shoes, leg control, or a walking/climbing gait**.

## Continuous supported baseline across person mass

| Person | Final rise | Overshoot | Peak line load | Peak phase current | Required wall-contact height relative to COM |
| --- | ---: | ---: | ---: | ---: | --- |
| 60 kg | 0.4955 m | 69.2 mm | 634.6 N | 19.21 A | +0.013 to +0.044 m |
| 70 kg | 0.4960 m | 66.2 mm | 685.0 N | 20.66 A | +0.037 to +0.074 m |
| 80 kg | 0.4965 m | 63.5 mm | 735.3 N | 22.11 A | +0.067 to +0.112 m |
| 90 kg | 0.4969 m | 61.2 mm | 786.4 N | 23.68 A | +0.105 to +0.160 m |
| 100 kg | 0.4972 m | 59.2 mm | 837.7 N | 25.29 A | +0.153 to +0.221 m |
| 110 kg | 0.4975 m | 57.5 mm | 888.8 N | 26.86 A | +0.215 to +0.300 m |
| 120 kg | 0.4977 m | 55.8 mm | 940.2 N | 28.47 A | +0.267 to +0.340 m |

All seven nominal cases pass the unchanged scenario and energy limits and
end brake-held. Ground force, brace force and brace torque are zero at every
observed RK stage. The wall reaction remains explicit and nonzero. **Every
one fails the feet-only necessary screen**: contact is required at or above
the COM. Passing seven masses is not proof about every person in the interval.

![Actual saved trajectories and independent statics](../work/contact-first-report-v1/contact-first-results.png)

Endpoint normal/tight pairs use identical inputs and 0.5/0.25 ms steps:

| Person | Final-rise difference | Peak-tension difference | Declared comparison |
| --- | ---: | ---: | --- |
| 60 kg | 0.0081 mm | 0.0024 N | Pass: <=2 mm and <=2 N, same outcome |
| 120 kg | 0.0035 mm | 0.0291 N | Pass: <=2 mm and <=2 N, same outcome |

## Faults: one unresolved numerical comparison remains

At 60/120 kg, moving remote loss and dual-drive power loss reach the expected
fault-held state with contact retained and no ground or brace support.
Remote-loss cases have zero descent after fault; 60 kg power loss has 2.58 mm.

The **120 kg power-loss coarse run is not accepted**: its interface-energy
mismatch is 0.028760 J against 0.02 J. One prospectively recorded half-step
run lowers that mismatch to 0.014269 J and predicts 21.44 mm descent, within
the 150 mm scenario screen. However, coarse/fine peak tension differs by
**3.299 N**, exceeding the unchanged **2 N** output-comparison limit.
The fine case passes its individual checks; the required pair does not.
No complete power-loss qualification is claimed. The investigation stops
here rather than adding solver development to the critical path.

A reporting correction is kept separate: legacy `summary.completed=false`
means the ascent was interrupted by a fault. The first new observer wrapper
incorrectly treated this as failure to finish the fault-stop scenario. The
read-only reviewer instead requires the exact `I2_2C_FAULT_BRAKE_HELD` terminal,
expected detector, applied brakes and all numerical/support limits. Original
receipts are unchanged; the 120 kg coarse energy failure remains a failure.
The producer is corrected for future runs, with a fault-versus-timeout test.

## Concrete next decision and stop conditions

1. **Design contact and harness geometry together.** Compare an explicit
   feet/leg-contact arrangement against an explicit pad/roller-assisted
   arrangement. Place contact on actual body/equipment geometry, include its
   force and moment capacity and mass, and solve both bodies' equilibrium.
   No freely relocated controller-selected contact point receives physical
   credit. Reject incompatible posture, reach or load paths before a mission.
2. **Reuse this motion/control baseline conditionally.** Carry one accepted
   contact representation into a continuous short ascent and repeat the
   60–120 kg sweep. A passing pad result must never close the feet/gait task.
   Preserve the existing direct-winding route as the deployment comparator;
   the E04 traction result does not resolve its tail/store or launcher joins.
3. **Resolve the 120 kg power-loss output error before a fault-envelope claim.**
   It is a bounded pending numerical question, not justification to restart
   the detailed capstan or structural-mode research programmes.

No mass/cost ceiling is invented. Price and the actual contact/harness/BOM
remain unresolved. Scope that still needs real evidence includes component
identity and brake response, rope/termination properties, contact friction,
fit, structural interfaces and physical validation. More accurate numerical
integration cannot supply those data. No hardware action was taken.

## Evidence and reproduction

New evidence: **20 case attempts: 14 complete trajectories and 6 failed
initializations**, plus the static grid. Seven targeted tooling tests pass
with unchanged sources (`work/contact-first-tests-v1`); no whole-repository
regression or renewed N11 acceptance is claimed. The compared campaigns use
identical underlying physics source hashes. The report retains per-receipt
hashes and separates original classifications from the read-only review.

- `work/contact-first-report-v1/summary.json`: consolidated outcomes, comparisons
  and provenance. `all_declared_fault_checks_met` is **false**.
- `work/contact-first-original-v1`, `contact-first-mass-range-v1`: nominal cases.
- `work/contact-first-front-v1`, `contact-first-front75-v1`: rejected inputs.
- `work/contact-first-statics-v1`: initial whole-body necessary screen.
- `work/contact-first-refinement-v1`: endpoint nominal half-step comparisons.
- `work/contact-first-power-loss-v1`, `contact-first-remote-loss-v1`: faults.
- `work/contact-first-power-refined-v1`: retained 120 kg half-step fault.
- `work/contact-first-followup-protocol.json`: bounded fault-refinement question.

From the repository root, use the existing Python environment and fresh output
folders. For example:

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
& .venv-r39-check/Scripts/python.exe -m scripts.contact_assisted_screen --output work/contact-first-reproduction-v1 --layouts original --masses 60 120
& .venv-r39-check/Scripts/python.exe -m scripts.report_contact_first --output work/contact-first-report-v2
```

The report command re-reads the named retained campaign set. It does not launch
physics or silently substitute a new reproduction. All runners reject existing
output directories. The original N/R/E receipts, free-body rejection, N11-S2
failures and unimplemented S3 remain intact.
