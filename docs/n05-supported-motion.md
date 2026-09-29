# N05 — supported useful-motion integration (sealed reduced checkpoint)

This is a **pre-attached, guided, reduced-fidelity** vertical slice. The actual
N03 package drives the N04 common mechanical/electrical state. It is not a
launch-to-capture mission, free-suspension demonstration or hardware approval.

## Physical boundary and initialization

- Total mass is 165.854012 kg for the 120 kg person case; the inactive second
  line and projectile are physically stowed, not removed from the inventory.
- Ideal guides hold transverse coordinates and attitude. Vertical carrier and
  person motion remain free. Guide reactions do no work because the constrained
  coordinate velocities are exactly zero; they are not hidden vertical lifting
  forces. The replay explicitly draws guide rails.
- A finite three-axis spring/damper represents the preattached receiver.
- Strap rest lengths remain 0.20 m inputs. Fresh equilibrium solves positions,
  including rope/receiver/strap extension, rather than resizing the straps to
  force equilibrium. Initial vertical force residual is about 2.8e-11 N.
- Cable EA is provisionally 250 kN, with one variational moving-material cell.
  Winding is the existing continuous-annulus reduction. Layer crossings, sag,
  detailed body articulation, real actuator delays and efficiency/thermal maps
  remain later obligations. The circuit has explicit current and physical heat,
  but the gearbox loss law is not yet a measured efficiency map.

## Runtime change and verification

The existing electrical join now exposes its common right-hand side and exact
sticking-coordinate map. Both small-step RK4 and a bounded SciPy Radau adapter
use that same law. No alternative force law or endpoint-only animation was
introduced. Fixed-guide coordinates are composed with clutch/brake constraints;
nonzero velocity cannot be silently erased to satisfy a new guide.

The stiff adapter stops at detected static-capacity, slip-zero, battery-current
or dump-switch events. The established explicit event-bracketing join resolves
the small right-hand neighbourhood. Heat has an independent positive-weight
quadrature check. Accepted-step/midpoint current and hold-speed peaks supplement
the coarser displayed frames. Numerical trial rejection never advances state.

`work/n05-interval-qualification-v1` recorded 33 passing focused tests, including
60/90/120 kg initialization, impossible brake rejection, unchanged guide
coordinates, explicit/stiff parity, refinement, and the existing port/drive
regressions. Subsequent changes require the refreshed qualification receipt;
that historical result is not a blanket current-source seal.

## Retained failures and actual fixes

1. **Motion probes V1/V2:** a NumPy scalar at the continuous-controller boundary
   was rejected by the strict electrical request interface. V1 also exposed a
   NumPy boolean report-serialization bug, leaving a failure restart but no
   complete summary. V2 retains the typed request error. Plain scalar boundary
   normalization and numerical-report normalization fix these; regression tests
   exercise both. This was not a physical feasibility failure.
2. **Nominal V1:** carrier-velocity feedback excited drivetrain/cable motion.
   A charge-current protection trip occurred at about 3.1185 s, followed by
   dump-threshold chattering and an invalid implicit trial bus voltage. The
   trace stops at 3.13956 s and is never labelled a completed lift. The electrical
   response remains a counterexample for N10/N12, not a qualified fault recovery.
3. **Controller correction:** velocity damping now acts on paid material length,
   the coordinate conjugate to the requested drive force. With fixed target its
   damping power is exactly `-C * length_rate^2`; a test checks this sign. Gains
   are recorded with controller state. This remains ideal exact-state continuous
   control; sampled/noisy sensor control belongs to N12.
4. **Nominal V2:** the 0.5 m motion and brake transfer completed without an
   electrical trip. Final rise was 0.505670 m, recorded peak current 48.644 A,
   maximum energy residual 3.84e-9 J. The hold-duration gate **failed**: isolation
   was at 5.620 s and the run ended at 15.600 s. The fix extends the declared
   nominal horizon to 16 s and times hold from actual isolation, not a planned
   switch time. The ten-second gate is not relaxed.
5. **Weak-brake V1:** the brake was degraded from 145 to 20 Nm after motion.
   The body began descending; a stringent heat-quadrature refinement budget
   rejected the interval at 5.70526 s. This remains a failed numerical campaign,
   not a completed fault result. The new path retries a smaller *time interval*
   from unchanged state, records every rejection, and retains the same heat
   checks. It does not clip negative heat or turn a failed quadrature into a pass.

## Controller sequence and scope

Preload ramps with the brake held. Brake release is inhibited unless its actual
reaction is below 5 Nm. A smooth half-metre retrieval command follows, then
powered settling, a provisional brake ramp, motor unloading, and guarded
isolation. The weak-brake case deliberately violates the hold requirement; its
successful simulation must expose descent, not claim a safe machine. Failed
preload must leave the brake applied and prevent movement.

## Sealed results

`work/n05-seal-v1/summary.json` passes all six seal categories. The current
source-frozen interval qualification has 36 passing tests; the seal runs seven
additional mission/export tests. These are focused tests, not the full repository
regression reserved for N16.

| Case | Actual outcome |
|---|---|
| Nominal V3 | 16 s complete; 0.505686 m rise; isolation at 5.62 s; 10.38 s brake-only hold; all declared checks pass |
| Refined nominal | Tolerance 1e-8 and maximum step 2.5 ms; same outcome; all output/event comparisons pass |
| Failed preload V2 | Release inhibited; displacement 4.44e-16 m |
| Weak brake V2 | Completes as an expected unsafe counterexample: loses about 0.426 m after lifting and ends descending at 2.033 m/s |
| Fresh-process resumes | From preload and isolation boundaries; final q, v and circuit states exactly match the baseline |

The nominal accepted-step/midpoint peak current is 48.644704 A, not a claimed
mathematical continuous-time maximum. Maximum energy residual is 3.84e-9 J
against the declared 0.01809 J physical-work-scaled gate. Refined event times
differ by at most 2.48e-11 s. Baseline wall time is 165.95 s and refined wall time
490.51 s, each including roughly 30 s compilation; no real-time claim.

The actual-state replay is `work/n05-replay-nominal-v1/replay.html`. Browser QA
checked readable geometry, support rails, scene modes, scrubbing and the final
16 s / 0.5057 m values. A partial failed trace was also inspected and retains its
failure banner. Export tests check the 27 rendered boxes against the 28-item
inventory (active point projectile/rope handled separately, plus the person).
Narrow-screen and full explorer qualification remain N17, not credited here.

N05 is complete only within its declared guided reduced scope. N06 addresses
the unresolved launch-energy, payout and capture problem using the same store;
it cannot inherit a launch pass from this supported retrieval slice.

Commands:

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
.venv-r39-check/Scripts/python.exe -m scripts.n05_mission --output work/NEW_NOMINAL
.venv-r39-check/Scripts/python.exe -m scripts.n05_mission --case failed_preload --output work/NEW_INHIBIT
.venv-r39-check/Scripts/python.exe -m scripts.n05_mission --case weak_brake --output work/NEW_WEAK_BRAKE
.venv-r39-check/Scripts/python.exe -m scripts.n05_qualification --output work/NEW_QUALIFICATION
```

`--resume PATH` uses the source-bound saved controller, material/circuit state,
clock and accumulated verification metrics. A changed input or source is not
silently migrated into that trajectory. `--config PATH` creates a fresh scenario.
