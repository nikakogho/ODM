# R13 positive clutch: reduced reference, not hardware qualification

The experimental model owns two rotary inertias and one axial engagement mass.
Periodic tapered clearance and a double-well retention potential produce both
rotary and axial contact forces from one shared potential. Contact damping and
axial damping have explicit heat ledgers. Positions and velocities are never
snapped to an engaged state. The housing is fixed in this reference.

All dimensions, inertia, compliance and retention parameters are provisional.
This is neither a selected tooth drawing nor a fatigue, fracture, actuator,
manufacturing or rated-torque calculation. It remains disabled in the supported
runtime and does not close R13.

## Retained evidence

Full regression `r13-positive-clutch-full`: **1,096 tests pass**, exact test-ID
coverage, no source changes during the run, 344.4 seconds. This seals only the
current reduced reference and regression compatibility, not the R13 chain.

- `r13-positive-clutch-focused-v4`: 12 tests cover potential gradients, power
  identities, independent open rotors, bistability, misalignment, restart,
  momentum, stop ownership, retention limits and same-stage feedback.
- `r13-positive-clutch-campaign`: 18 short cases complete with exact restart.
  The aggressive closing pulse reaches about 2,877 N contact force and 232 Nm
  tooth torque. Numerical completion does not make this a suitable design.
- `r13-clutch-soft-engagement`: three timestep levels using an ideal noiseless
  feedback actuator; peak actuator force about 207 N, contact force 183 N and
  tooth torque 18.3 Nm. Fine energy closure is about -6.1e-8 J. The final state
  remains closed after actuator power removal under the declared 1 Nm load.
- `r13-clutch-retention-screen-v2`: all three declared gates pass. The original
  flank width has a reduced-model retention limit of 20.53 Nm and rejects a
  50 Nm static equilibrium. A steeper 0.005 rad flank gives a model limit of
  123.17 Nm and retains the screened 50/100 Nm equilibria. These are retention
  limits, not strength ratings. Signed torque was screened as well.

The original retention-screen reporting failure is preserved separately. The
initial focused-test failures are also retained; later directories contain the
corrected runs. No failed evidence is relabeled as passing.

## Remaining obligations

Validate backlash reversals and boundary restarts over longer durations;
establish timestep convergence of impact peaks, not only energy; model realistic
actuator dynamics and sensing; establish actual tooth geometry/material and
failure limits; include carrier reaction and correct brake/limiter placement;
then rerun the complete supported-chain fault and endurance gates. Ideal
feedback and a convenient retention potential cannot substitute for these.

## Higher-load follow-up (not qualified)

The parameterized runner now allows explicit load, flank width, duration,
load-transfer ramp and timestep inputs. With the steeper 0.005 rad flank,
`r13-clutch-50Nm-dynamic` transfers 50 Nm in 4 ms. All restarts are exact but
the fine energy gate fails; peak tooth torque reaches about 699 Nm and the
ideal actuator saturates at 300 N. Static retention alone did not predict this
impact load.

`r13-clutch-50Nm-slow-transfer` instead prescribes a 100 ms load ramp and runs
for 200 ms. Peak tooth torque falls to roughly 169 Nm and the actuator peak to
207 N. The last two peak values differ by about 0.9%, but the energy discrepancy
is not monotonically converged (about -157, +106, +8.4 microjoules across the
three timesteps). No strength, controller or full-chain qualification follows.
The prescribed load ramp needs an actual load-transfer mechanism in the joined
model; it cannot be assumed available under arbitrary supported-load conditions.

The next two finer timesteps (`r13-clutch-50Nm-slow-transfer-finer`) retain
exact restart and peaks near 169 Nm, but the finest energy error worsens from
-0.62 to -3.11 microjoules. Its declared energy gate still fails. Boundary-aware
integration remains necessary; a smaller timestep alone has not sealed it.

## Boundary-aware numerical follow-up

The optional adaptive reference never projects energy or changes the physical
state to enforce conservation. It compares one RK4 step with two half steps,
and allocates a fixed absolute energy-error budget across the accepted pieces
of each outer interval. Floating-point allowance is separately accumulated.
Allocating error strictly proportional to each tiny subinterval failed at a
derivative discontinuity; the three failed attempts and their diagnostic times
are preserved under `r13-clutch-50Nm-adaptive[-v2/-v3]`.

`r13-clutch-50Nm-adaptive-v5` completes the 200 ms / 50 Nm / 100 ms ramp case
at outer intervals 10 and 5 us with exact restarts. Peaks include both accepted
half-step endpoints, not only the coarser saved plot samples: 169.0145012 and
169.0145015 Nm tooth torque, about 281.691 N contact force and 206.734 N ideal
actuator force. Energy closure is -3.35e-10 and -1.36e-10 J. The independently
accumulated absolute local defects are below 8e-10 J; reported roundoff
allowance is below 4.3e-11 J. Sixteen focused tests pass, including a contact
boundary crossing's total energy-error budget and unchanged-state failure.

This qualifies this declared reduced numerical case, not actual tooth strength,
real actuator feedback, arbitrary load transfer, fatigue or the R13 joined
drive/body chain. The first report predated a full suite with this adaptive
helper; its ordinary focused tests and retained campaigns were the evidence
until the subsequent full regression. That subsequent main-checkout run,
`r13-conservative-repair-full`, now passes **1,122 tests**, exact IDs and
unchanged sources, 442.3 seconds. It includes this adaptive helper but does not
override the full-chain and hardware limitations above.
