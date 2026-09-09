# R33 validation protocol — preregistration draft

Status: computer-side protocol draft. Not final R33 acceptance: procedures must
be bound to the final integrated model and its R30 configuration inventory.
No measurements were acquired. This specifies evidence requirements, not
instructions to conduct human loading or hazardous physical experiments.
Any later physical programme requires an appropriately qualified test facility
and its own fixture, containment and risk review. Use instrumented surrogates,
not people, for initial system evidence.

## Executable analysis checkpoint

`r33_analysis.py` adds byte/configuration-bound, declared-clock pointwise
comparison with PASS / FAIL / INCONCLUSIVE outcomes. Excess uncertainty cannot
turn a bad or unresolvable result into a pass. It reports signed residuals,
bias, RMS and maximum error, and forbids extrapolation. Uncertainty bounds are
conservative additive planning bounds, not asserted confidence intervals.
Linear interpolation error must be covered by the numerical bound; unresolved
peaks require separate bandwidth qualification.

The scaled Jacobian/SVD helper exposes local rank deficiency and conditioning;
it never treats local full rank as proof of global identifiability. Neither
helper qualifies a record as real evidence or performs automatic calibration.

**28 focused tests pass** with exact coverage and unchanged source: 15 new
analysis tests plus 13 record/campaign importer tests. Cases include bias,
scale error, clock uncertainty, invalid numbers, uncertainty overlap, missing
time support, configuration mismatch, collinearity, underdetermination and
unit scaling. Evidence: `simulation/results/r33-analysis-tests-v1/`.
All new records are explicitly synthetic/diagnostic.

## Evidence inventory and model questions

| Procedure family | Required observations | Parameters or discrepancy addressed |
|---|---|---|
| P01 geometry and mass | Exact bought-part revision; dimensions, installed mass, COM and inertia with frame definitions | Drawing compatibility and mass distribution; never infer inertia from nominal motor size alone |
| P02 motor/gear | Shaft speed, torque, phase/bus current, voltage, temperatures and operating quadrant | Torque constant, loss/efficiency map, thermal response and backlash relevance |
| P03 brake/clutch/limiter | Separate shaft angles/speeds, torque, state signals, actuator input and temperatures | Delay, retained inertia, slip/engagement work, dynamic capacity and fade |
| P04 battery/ESC | Cell/pack/bus voltage, current, switch states, thermal channels and exact firmware | OCV/resistance versus SOC/temperature, regen, isolation and dump topology |
| P05 rope/terminations | Free length, end displacement, force, environment and specimen history | Nonlinear stiffness, damping, hysteresis, creep, termination compliance |
| P06 guide/capstan/store | High/tail tensions, line speeds, rotor speed, payout length and heat | Traction, slip, bending/payout resistance, capacity, winding repeatability |
| P07 flight | Synchronized projectile pose/velocity, actual payout, launch input and recoil | Coupled launch energy, drag/attitude, moving line effects and aim variation |
| P08 receiver/substrate | Contact pose, receiver/base motion, force/torque and retention feedback | Capture/rebound, compliance, keeper state and failure boundary |
| P09 body/harness surrogate | Segment pose, strap length/tension, contact distribution, mounting geometry | Fit, load sharing, compliance/sliding and body moment; not tissue tolerance |
| P10 controls/sensors | Commands, raw sensors, estimates, clocks, state transitions and actuator response | Latency, disagreement, missed detections and common-mode blindness |
| P11 integrated trajectories | All relevant above channels on one time base | Continuous mass/energy state, peak loads, stopping distance and pose |
| P12 endurance/environment | Repeated duties, thermal soak/recovery, changed conditions and inspection metadata | Accumulated heat, drift and model validity over repeated operation |

For each record preserve raw bytes, original source, specimen/assembly identity,
procedure revision, input/configuration hash, processing revision, acquisition
time, sensor calibration and uncertainty. Catalogue data may constrain a rating
but cannot stand in for a measured transient from this assembly.

## Partitions and independence

Before inspecting outcomes, assign complete experiment groups to calibration,
held-out or diagnostic partitions. Group by shared specimen, setup, acquisition
session and materially shared preprocessing—not just filename. Keep all time
samples of one run together. Calibration on one configuration and validation
on a correlated duplicate under another name is leakage.

Use `inspect_measurement_campaign.py` to validate bytes, identities, declared
groups and configuration bindings. Its schema cannot establish truthful
metadata or physical independence. Synthetic records remain diagnostic only.
Records with clipping, missing channels, insufficient bandwidth, unbounded
clock offset or undocumented transformations cannot qualify the affected output.

## Sampling and uncertainty budgets

Define the shortest decision-relevant event time tau and maximum relevant
frequency f before acquisition. As initial planning rules, seek at least 20
samples over tau and sampling at least 10 f, with an appropriate analog
anti-alias filter. These are planning heuristics, not a guarantee that an
impact peak is resolved. Demonstrate peak/integral stability under increased
instrument bandwidth/sample rate and preserve filter phase response.

Report timestamp standard uncertainty separately. At steep slopes, propagated
clock uncertainty contributes approximately |dy/dt| u_time to an output's
uncertainty. Uncertainty budgets must include calibration, repeatability,
resolution, drift, mounting/alignment, synchronization, processing and their
correlations. Do not treat shared calibration bias as independent noise that
vanishes with more samples. Follow the distinction between uncertainty sources
and their propagation in the [JCGM measurement uncertainty guide](https://www.bipm.org/en/web/guest/publications/guides).

Budget numerical and measurement uncertainty below the predeclared engineering
discrepancy limit; provisional allocation is no more than one quarter each.
If the available instrument/model cannot resolve that budget, return
INCONCLUSIVE, not PASS and not an artificially widened interval. Existing
numerical 2 mm / 2 N refinement limits remain numerical criteria, not empirical
accuracy or human-safety limits.

## Preregistered comparisons

Every procedure names its channels, frames, exact alignment operation, time
window, outputs of interest and numerical/measurement/discrepancy tolerances
before the held-out record is opened. Align by measured trigger/clock mapping,
not by optimizing a time shift to hide model lag. No extrapolation outside
measurement support. Event peak, event time, impulse/work, steady bias, RMS
error and maximum error are different outputs and must not substitute for one
another. Compare signed errors as well as magnitudes.

Use an absolute-plus-relative tolerance based on a preregistered physical scale,
not a relative error divided by a near-zero measurement. Preserve every failed
channel/case. Check residuals against time, load, speed, geometry and temperature;
a small aggregate score can hide structured model error. This follows the
[NIST guidance on residual-based model checks](https://www.itl.nist.gov/div898/handbook/pmd/section4/pmd44.htm).

## Calibration and identifiability

Fit calibration groups only. Bound parameters by independently justified
ranges; carry non-identifiable parameters as uncertainty rather than claiming
unique fitted values. Perturb each parameter at multiple step sizes, scale
the sensitivity columns by physical parameter/output scales and inspect rank,
singular values and parameter correlations. Rank deficiency means the selected
observations do not distinguish parameters locally; full rank alone is not
global identifiability. Use profile or multi-start checks for important
nonlinear parameters and retain plausible alternatives in prediction ranges.

Freeze model, fitted parameters, preprocessing, source hashes and thresholds
before held-out evaluation. A revision prompted by a held-out failure turns
that evidence into development evidence; new untouched cases are then required.
Do not claim reliability probabilities from a handful of successful captures,
or extrapolate pressure outputs into injury thresholds.

## Completion gates

R33 requires executable analysis tests with diagnostic synthetic records,
including intentional bias, scale error, clock shift, missing/clipped channels,
rank deficiency, invalid uncertainty and partition leakage. It also requires
final procedure-to-state/output coverage for the integrated R29/R30 model.
R34 qualifies actual evidence, R35 fits/assesses identifiability, and R36 reports
held-out discrepancies. This draft alone closes none of those empirical gates.
