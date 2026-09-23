# R30 curved motion, slack and stability campaign

## Scope and declared comparisons

The motion fixture is the deliberately strongly curved elastic reference:
EA 10 kN, material density 0.2 kg/m, 3 m material length, and end traction
[1,-2,1] N under gravity. It is a numerical stress fixture, not the purchased
rope or the 120 kg person mission. Carrier, hook and reel remain dynamical;
constant external support forces balance the continuum starting loads.
The initial internal velocity is a transverse sinusoid of amplitude 1 mm/s.
No derivative residual is subtracted and no physical state is reset.

Runs use 8 and 16 cells, 30 ms duration, DOP853, acoustic step fractions 0.4
and 0.2 with tolerances 1e-7 and 1e-8. This is 600 times the previous coupled
50 us probe and approximately 2.24 longitudinal acoustic traversal times.
It is not a long-duration person mission or implicit-solver performance test.

Per-run gates: completion, accounted energy error <=1e-7 J, closure <=1e-8 m,
momentum error <=1e-7 kg m/s, maximum material speed <=0.01 m/s. The energy
gate includes signed numerical defect and external work; it is not an
entropy-stability or physical-energy-conservation certificate.

Trajectory comparisons use 61 common sample times. Declared temporal limits:
endpoint position 1e-7 m, material velocity 1e-6 m/s, gradient 1e-7, endpoint
traction 1e-4 N. Spatial limits: 1e-6 m, 1e-4 m/s, 1e-5, 1e-3 N respectively.
Fine-cell averages are conservatively paired before spatial comparison.
Two meshes can establish sampled agreement, not an asymptotic order.

Slack testing includes positive/zero/negative strain in zero gravity, boundary
characteristic tension approaching and crossing zero, and time integration
after removal of terminal support. Refusal is a retained outcome, not a
successful physical slack transition. The last accepted step is distinguished
from the last RHS probe, which may belong to a rejected trial stage.

Additional stress cases use an 8-cell 0.3 s run with ten times the initial
transverse wave amplitude, and a 30 ms alternating-cell transverse disturbance.
The former spans about 22 acoustic traversals. The same 0.01 m/s speed ceiling
is retained; completion alone is not a stability pass. These cases still
use the soft reference, not the stiff purchased-rope assumptions.

## Main campaign results

`work/r30-curved-motion-campaign-v1` completed all four 30 ms motion runs and
all per-run gates. The retained static slack sweep matched all 12 declared
acceptance/refusal expectations. These are separate results: matching a
refusal expectation does not qualify slack physics.

`work/r30-curved-motion-stress-v1/comparisons.json` records temporal agreement
passing on both meshes. The largest temporal material-velocity discrepancy
was 7.26e-13 m/s. This very small difference is for this smooth, modest wave
and these timesteps, not a general solver-error bound.

Spatial 8/16-cell differences were 1.15e-8 m in endpoint position, 9.68e-5 m/s
in material velocity, 6.60e-6 in gradient and 3.46e-5 N in endpoint traction.
All pass the declared limits, but velocity uses 96.8% of its allowance and
is about 9.7% of the initial wave amplitude. Spatial convergence is **not
settled**. More meshes and less dissipative spatial error assessment remain.
The initial sinusoidal velocities are center samples, not exact subcell
averages, so their small initial mesh mismatch is included in these errors.

## Slack outcome: fails physical transition qualification

Removal of terminal support reaches the last accepted step at 0.0066 s.
A subsequent RHS probe at 0.006628164965809281 s refuses with
`Reconstructed taut boundary clamp would activate`. The probe time is not a
localized event time. No state is projected, reset, continued with negative
tension, or silently switched to another backend.

The original backend therefore **cannot yet simulate this slack transition**.
The unloading case also exceeds the wave fixture's 0.01 m/s speed ceiling;
that ceiling is not a physical stability criterion for this release case,
which starts with a 0.1 m/s hook speed. The domain refusal, not this ceiling,
is the decisive missing functionality. Energy, closure and momentum accounting
remained within their gates over the retained accepted portion.

Next work needs an explicit taut/slack state and boundary-transition treatment,
localized events and compatible force/energy bookkeeping. Merely clamping
the tension or catching the exception and restarting would not qualify it.

## Stability interpretation and numerical damping

The cited traversal counts use the **fast longitudinal** speed sqrt(EA/rho).
The excited transverse waves are much slower: the reference's local tangent
stiffness gives speeds about 2.7-4.5 m/s, so a 3 m traversal takes roughly
0.7-1.1 s. Even a completed 0.3 s case is less than one such traversal. Do not
describe these tests as 22 traversals of the excited transverse wave.

At 30 ms, the fine-step 8/16-cell runs accumulate numerical defects of
2.75e-8/2.87e-8 J, about 18.4%/19.2% of the initial 1.5e-7 J perturbation
kinetic energy. These are numerical-ledger quantities, not physical heat.
Their magnitude and the close-to-limit mesh discrepancy mean that bounded
decay is not sufficient evidence of accurate wave propagation. The acoustic
flux uses the fast longitudinal speed for dissipation in every direction;
a separate assessment of transverse damping and reconstruction energy remains
necessary. The old cell-average stored energy is not a resolved subcell law.

Runtime environment observed during this campaign: Python 3.14.6, NumPy
2.5.2, SciPy 1.18.0, with OPENBLAS_NUM_THREADS=1 and OMP_NUM_THREADS=1.

## Additional stress outcomes and energy-screen failure

| Case | Duration | Bounded-motion/accounting gates | Energy-growth screen |
| --- | --- | --- | --- |
| Alternating-cell transverse disturbance | 30 ms | Pass | Pass |
| Tenfold transverse wave | 0.3 s | Pass | Pass |
| In-plane wave | 30 ms | Pass | **Fail** |

The tenfold wave's original 120 s wall budget stopped it at an accepted
0.2435078 s. That incomplete receipt is retained in stress-v1. Stress-v2
reruns the same physics, steps and tolerance with a 240 s wall allowance;
it completes in 136.26 s. This changes computation allowance only, not the
numerical or physical gates. The in-plane wave completes in 6.44 s.

The in-plane numerical defect reaches **-2.196e-6 J**, or **14.64 times**
the initial perturbation energy. The final defect is -1.499e-6 J. The energy
ledger balances because this quantity is recorded, but that is not passivity.
`work/r30-curved-motion-energy-audit-v1` adds a separately identified **post-run**
screen for energy growth exceeding max(1e-10 J, 1% initial wave energy).
Four sampled cases pass, the in-plane case fails. The allowance was not a
predeclared campaign gate and is not presented as one. The excess is much
larger than floating-point energy-accounting error.

This does not prove physical instability: the current stored-energy function
does not resolve the reconstructed subcell geometry. It does show that the
integrated reconstruction and existing energy representation cannot yet be
qualified as a passive physical model. Resolving this mismatch, checking
force/energy consistency and repeating refinement are required before adoption.
The alternating-cell run loses about 99.8% of its initial energy into the
numerical ledger, also illustrating why boundedness alone is insufficient.

## Additional slack ambiguity

With gravity, rho=0.2 kg/m, EA=10 kN, 1 m length and 8 cells, a uniform
average gradient [0.9,0,0] produces zero endpoint tension under the original
local law. The hydrostatic reconstruction instead returns endpoint vectors
[0.1373509,-0.122625,0] and [0.1373509,0.122625,0] N. It selects a curved taut
within-cell interpretation; the same average does not identify actual slack.
This is a retained representational ambiguity, not a passing slack model.

## Test receipts and decision

`work/r30-curved-motion-tests-v2`: **45 focused unit/regression tests pass**,
with source hashes unchanged, including checks that incomplete traces,
duplicate clocks, physical disagreements and numerical-energy growth cannot
be relabeled passing. These test counts do not turn the physical scenario
failures into successes. Earlier receipts are retained.

**Do not promote the backend.** Taut bounded-motion samples pass; physical
slack transition is unsupported; the in-plane energy-growth screen fails;
spatial accuracy and transverse damping remain unresolved. Next work is
energy-consistent state/reconstruction design and explicit slack handling,
then these same adversarial tests plus further meshes and longer coupled
missions. These are computer-completable issues, not a real-world-only blocker.
