# N10E.1 supported service-motion integration

This is the next useful-motion join, not another isolated port check. Reuse the
N10 fixed-housing winch with a 120 kg point payload and a compliant one-cell
cable. Its 55 kg fixed housing remains supported by the environment and is not
silently included as a moving wearable mass. The N09 package and N11 wearer
are distinct, still-open joins.

## Continuous sequence

1. Hold the payload with the pressure-free spring brake; clutch engaged.
2. Ramp actual motor force to unload the brake. Permit air release only after
   a measured-in-model reaction check (5 Nm residual); exact-state feedback is
   explicitly a control reference pending N12 sensor integration.
3. Let finite valve/gas/piston dynamics release the pads. Command a smooth
   0.1 m material movement over 1 s, first retrieve and then descend in a
   separate case. Position/velocity feedback drives the existing actual-current
   inverter. Do not prescribe payload motion or brake-capacity ramps.
4. Stop with the motor, wait at the target, vent the release chamber, transfer
   the load to the spring brake, and ramp motor demand down. Isolate only after
   actual current and mesh load are small. Continue to a 3 s final clock.
5. Carry all current, bus, gas inventory, piston, backlash and heat states
   through every phase; repeat a cycle only from the previous final state.

The initial test boundary uses the reference battery at 50 V, not full, to
avoid conflating service control with full-battery dump switching. Add full
battery, gate-power loss, blocked exhaust, hot dump and worn pads as separate
declared variants after the basic motion is correct. Full-battery switching
runtime is measured rather than assumed cheap. A reduced/averaged switching
model would require a separately declared comparison against the event model.

## Prospective checks

- One complete nominal retrieve and descend trace, not merely successful time
  integration. Preload/release/stop/transfer/hold outcomes must all be reported.
- 0.1 m target material movement within 0.005 m at the stop, final payload
  speed below 0.01 m/s, peak phase current at most the configured 100 A, and
  no accepted bus-domain violation. Final material drift after isolation below
  0.001 m; payload elasticity and its motion remain visible.
- Global energy gate 1e-5 J for the reduced bench, pneumatic mass 1e-10 kg,
  existing per-interval independent heat/thermal-partition checks. Accumulate
  errors from the initial state; no interval-by-interval reset can hide drift.
- Compare 1e-7 and 1e-8 time tolerances with common physical-time observations:
  material/payload position 1e-4 m, velocity 1e-3 m/s, current 0.1 A, heat 0.01 J,
  phase/event time 1e-4 s. Discontinuous switch-side values are labelled, not
  silently compared as smooth signals. Retain failing traces.
- Exact restarts at phase boundaries, including all optional model/state fields.
- Initial investigation budget 10 minutes/case, 30 minutes per failed-method
  investigation, with explicit review rather than automatic endless retries.

These are provisional engineering/numerical gates, not human safety limits or
part ratings. Passing this supported bench cannot close free-suspension,
distributed guide/slack, full mission duty or physical validation obligations.

Initial clock schedule, declared before the first run: preload ramp 0–0.15 s;
preload check/release request at 0.2 s; target travel 0.4–1.4 s; stationary
motor-controlled settling to 1.8 s; brake vent at 1.8 s; motor unloading
2.0–2.3 s; guarded isolation from 2.3 s; hold until 3 s. The longer settling
and transfer intervals replace the initial 2 s sketch before any outcomes.

## Development attempt v1 and bounded correction

`work/n10-service-retrieve-v1` stopped at 0.2 s: brake preload residual was
-18.72 Nm, so air release was inhibited. Energy stayed within 8.15e-10 J and
sources were unchanged. Runtime 47.422 s. The inherited pneumatic-only bench
used a 60 A limit, 16:1 gear and 100 Nm/rad mesh. Its actual 56.95 mm winding
radius requires 61.43 A even for static 120 kg support before added losses;
the very soft mesh also retained substantial rotor oscillation at the check.

Version 2 uses the already documented N04 provisional service assumptions:
25:1 gearing, 10,000 Nm/rad mesh stiffness and 100 A current command ceiling.
These are not inferred measurements or purchased-gear ratings. Other physical
parameters, target motion and the preload/energy gates remain unchanged.
The 16:1 failed trace is retained; a passing 25:1 trace cannot qualify it.
The v2 constructor rejected its inherited explicit-step ceiling; v3 uses
N04's 1e-5 s ceiling as well. No v2 trajectory exists.

## Service-controller and runtime findings

The source-frozen v3 reference run stopped at the 10-minute review budget:
1.889397 s simulated, 610.001 s wall, peak current 45.0031 A, maximum cumulative
energy discrepancy 4.657e-9 J. It passed preload but is not a complete mission.
The stopped position was about 16 mm short of the requested 100 mm movement.
The explicit 6% load-dependent gearbox loss creates a steady offset in the
initial proportional/velocity controller. This is not a solver error.

The independent initial-RHS backend probe in `work/n10-service-backend-v1`
matches the existing compiled backend to 3.701e-16 absolute derivative error
and zero energy difference. Compilation/first evaluation took 103.790 s;
repeated evaluations took 0.777 ms versus 2.078 ms for the reference backend.
This is a scoped performance probe, not full motion qualification. The compiled
service trace is compared separately and preserves identical physical inputs.

Next controller correction: invert the explicitly assumed gearbox-loss port
using an observed gear speed, while retaining the position/velocity loop and
all physical losses. The assumed controller loss coefficient is separate from
the plant input so future uncertainty tests can mismatch them. A cheap independent
lumped-mass/current-lag screen already checks both movement directions, before
spending on the full pneumatic/cable join. Exact-state observations remain a
reference-control assumption pending N12, not measured-sensor validation.

Before accepting any nominal service result, enforce the already specified
motor-stop requirement at the vent boundary: target position within 5 mm and
both material/payload speeds below 0.01 m/s. The first exploratory launcher
continued its fixed vent schedule even after undershoot; it cannot receive a
nominal pass. Preserve that trace rather than reinterpret it as a successful
service-brake cycle. Add common-clock dense samples and phase restart probes
for the corrected trajectory's temporal qualification.

The compiled exploratory run (`work/n10-service-retrieve-compiled-v1`) also
hit the review budget: 2.63 s simulated in 648.519 s, including compilation.
It held the drum after isolation, stayed below 45.0031 A, and retained a maximum
4.750e-8 J global energy discrepancy, but failed position and duration gates.
At the tail, one 10 ms interval required 604 Jacobians / 78,553 mechanical RHS
calls, versus only 5,024 ledger calls and no quadrature refinements. The chamber
was only 0.000901 Pa above ambient. The fixed relative internal-energy
perturbation crosses a much larger pressure range, smearing the square-root
orifice derivative. This is a specific derivative-resolution hypothesis, not
a justification to change the physical flow law or loosen the energy gates.

## Corrected controller attempt and exhaust-flow cancellation

`work/n10-service-retrieve-corrected-v1` reached 2.86 s, but is a failed,
incomplete mission. The actual motor-stop guard at 1.8 s passed: material
position error -0.8673 mm, material speed 7.8595 mm/s, payload speed
7.7295 mm/s. Guarded isolation subsequently occurred and the drum stayed
within the position/hold gates. Peak current was 45.1977 A and cumulative
energy discrepancy stayed below 4.424e-9 J over accepted states. The next
interval exhausted independent ledger quadrature refinement, after 631.052 s
total run time; only 287 of 301 common-clock samples exist. No final pass.

The chamber was only 2.012 micro-Pa above ambient. The isentropic nozzle
formula evaluated `r^(2/gamma) - r^((gamma+1)/gamma)`, subtracting nearly
equal quantities. The retained next-interval diagnostic reproduces the
quadrature failure with the reference backend, isolating the problem from
compiled mechanics. The exhaust-enthalpy rate has spurious second differences
up to 5.57e-7 W on its 1,001-point inspection grid.

The bounded correction factors the *same* expression as
`exp(2/gamma * log(r)) * -expm1((gamma-1)/gamma * log(r))`, using `log1p`
on the pressure difference. There is no pressure deadband, flow clipping,
heat reset or tolerance relaxation. Independent 80-digit Decimal checks cover
choked/subsonic flow, three pressure scales/gammas, and a one-ULP positive
pressure difference. A fresh diagnostic at the retained physical state
completes the previously failing 10 ms interval in 0.638 s; exhaust-rate
second differences fall to 2.58e-8 W. That local result is not authorization
to reuse a cross-source checkpoint as a qualified mission. Full normal and
refined runs start from the original initial state.

The corrected observer also uses the actual lagged valve fractions when
reporting gas flow. Earlier service artifacts reported instantaneous-command
flow diagnostics; their integrated pressure/state dynamics did use actual
valve lag. Old artifacts remain untouched and are not relabelled.

Prospective comparison and restart tools are `compare_n10_service.py` and
`verify_n10_service_restarts.py`. The latter checks two independent fresh
processes loading all phase checkpoints and taking a 2 microsecond
continuation; that is not a second full mission replay. Qualified full-cycle
restart equivalence remains a separate obligation.

### Further retained failures and equality-window review

The stable-expression full retrieval v1 passes the earlier quadrature point,
then stops at 2.89 s on the mechanical-evaluation budget (100,001 calls;
578.701 s wall). Its chamber gauge pressure is 0.907 micro-Pa. The refined
v1 hits the 600 s case-review budget at 1.920169 s, with matching motion and
passed motor-stop gate but before isolation. Neither is a full pass.

The derivative fallback introduced to protect exact equality used a fixed
1 micro-Pa window. It is now too broad for this late-time, still-resolved
flow branch. A prospective candidate scales that equality window to
64 times floating-point epsilon times the pressure scale, keeping the old
secant only for unresolved equality. The physical flow law remains unchanged.
At the saved 2.89 s state, a fresh 10 ms reference-backend experiment finishes
in 1.191 s (normal) / 0.799 s (refined), with identical mechanical endpoints
and 5.871e-11 maximum pneumatic-state difference. The old method hits the
120 s interval budget. Fifteen candidate/focused checks pass, including the
previous worn-pad equilibrium regression. A longer tail is required before
adopting the candidate; a 10 ms success alone does not establish robustness.

The refined full-case runtime budget also needs a recorded review: cold
compilation takes about 124 s and the refined movement costs about twice the
normal movement. A subsequent frozen numerical qualification batch may use
1,200 s per case, with the same 120 s interval budget and unchanged accuracy
gates. This is a wall-time budget change, not a repaired failing result.

### Physical low-flow validity is a separate question

The current inviscid nozzle-equivalent restriction has no viscosity or
declared throat geometry. Numerically resolving arbitrarily small pressure
differences cannot establish its physical validity. NIST distinguishes
laminar gas-flow modelling, including viscous and thermal effects, from
critical-flow venturi treatment ([NIST flow-meter modelling overview](https://www.nist.gov/programs-projects/understanding-flow-meters),
checked 30 September 2026). That source does not calibrate our valve.

Before long holds/repeated duty, quantify the selected restriction's
low-flow regime and sensitivity. Any viscous transition must be an explicit
physical model/input revision with limiting-case and sensitivity evidence,
not an undocumented pressure deadband installed solely to speed the solver.

The expanded equality-window experiment fails the normal tail's ledger
quadrature after 117.133 s; the refined tail completes in 132.511 s. The paired
experiment therefore fails, even though its short 10 ms probe passed. The
normal descent run also stops at 2.89 s / 503.440 s wall on the evaluation
budget. Its 1.8 s stop has +2.495 mm position error and -8.982 mm/s payload
speed, and peak current is 42.3081 A, but it is not a complete mission.
The proposed next physical-model revision is specified separately in
[the low-flow contract](n10-low-flow-restriction-contract.md).

## Guarded campaign artifact repair

The first guarded viscous retrieval reaches its final 3 s checkpoint, but the
campaign is unsealed: the completed-grid flag was a NumPy Boolean and final
JSON writing failed. All phase/final checkpoints are retained in
`work/n10-guarded-service-campaign-v1`; the full observation history was lost,
so no time-comparison pass is inferred from that endpoint. Remaining campaign
cases were not run.

Complete-grid validation now returns a native Boolean, explicitly rejects
nonfinite clocks, and saves every observation incrementally. A real 10 ms
integration test exercises the complete-grid report-writing path, while
correctly keeping its full-mission flag false. Seventeen focused tests pass
in `work/n10-service-report-tests-v1` (2.512 s, sources unchanged). Fresh
full nominal and fault campaigns must supply the actual qualification.

## First sealed guarded retrieval and restart

`work/n10-guarded-service-campaign-v2/retrieve` completes all 301 physical
samples through 3 s and passes the declared single-run gates in 495.025 s
including compilation. Final paid-length change is -0.100232571 m; peak actual
current is 45.197676 A and maximum reported energy discrepancy is 4.541e-9 J.
The holding guard precedes motor unloading. Isolation occurs at 2.31 s,
not at the 2.30 s request: the earlier mesh-torque check refuses it.

Two fresh processes load all ten checkpoints and execute short continuations.
Each additionally reruns the entire isolated 2.31-to-3 s tail (69 intervals).
Both exactly match the uninterrupted final state and each other, recorded in
`work/n10-service-restarts-v1`; wall times are 162.666/160.847 s. The scope is
not a full-mission replay starting from every phase checkpoint. The tighter
full retrieval and the opposite-direction pair remain pending at this update.

The saved-state plot is `work/n10-service-figure-v3/motion.png`, rendered and
visually inspected. The payload retains small elastic oscillations while
the paid length is held. This is not evidence of a fully settled body or a
free-wearer simulation; the bench's endpoint-speed gate is 0.01 m/s.

The no-release fault pair completes and passes its separate response/time
comparison: no commanded movement is authorized, then brake holding and drive
isolation occur. Its nominal mission flag remains false. Those artifacts are
under `work/n10-fault-service-campaign-v1/no_release*`; slow-release and blocked
exhaust are still running, so the overall fault campaign is not sealed yet.

The tighter retrieval has subsequently completed in 585.150 s. Its paired
comparison passes all declared outputs and event gates: maximum paid-length
disagreement 2.006e-11 m, current disagreement 2.477e-6 A and event-time
disagreement 6.0e-10 s. Both runs retain five brake switching events, including
brief re-slip during transfer. This does not establish a rated service-braking
duty for a holding caliper. Normal descent also completes in 297.126 s with
101.774293 mm payout, 42.308080 A peak and 5.938e-9 J maximum energy discrepancy;
its refined comparison remains pending. Slow-release inhibition now also
passes its full paired fault-response comparison.

The nominal campaign is now sealed: all four direction/tolerance runs and
both comparisons pass, sources unchanged, 1,831.716 s total wall time.
Descent's maximum paid-length disagreement is 1.558e-11 m and event-time
disagreement 2.323e-10 s. Two fresh-process descent restarts also pass:
141.560/145.580 s, all ten checkpoint probes and the exact uninterrupted
2.30-to-3 s held tail (70 intervals). See `work/n10-descent-restarts-v1`.

This completes E.1's declared supported service verification, not N10 overall.
The ideal clutch, moving housing, physical actuator choice, long duty,
temperature/wear extremes and broader electrical faults remain obligations.

The three pneumatic-fault pairs are also sealed: six 3 s runs, three passing
response/time comparisons, sources unchanged, 2,009.503 s total. Blocked exhaust
retains motor support and refuses unloading/isolation at both tolerances.
That is a conditional support response while power remains, not independent
holding or protection against a second power failure.
