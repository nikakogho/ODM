# Powered retrieval: reel motion is not supported-body motion

This is a new R13/R24 enabling experiment in the translating material-flux
branch. It does not close the rotating-harness integration gate.

## What is now being tested

The earlier transfer tests started from motor-supported equilibrium and handed
the load to a brake. This experiment instead keeps the clutch connected and
the brake off while the motor actively retrieves cable under gravity. It retains
the actual modeled current, DC bus, compliant gear, variable winding radius,
distributed finite-EA cable and compliant pre-attached receiver on one clock.

The load is the existing 120 kg person plus 40 kg carried-mass reference,
represented as one translating body. Motor conversion remains 140 KV with the
provisional ratio 16 and mesh stiffness 100,000 N m/rad. A 120 A command clamp
is an explicit numerical assumption, **not a verified motor or ESC rating**.
Neither startup from an applied brake nor the subsequent stopping sequence is
part of this experiment.

## First policy: control reel speed

`retrieval_reference.py` ramps the requested material retrieval speed to
0.1 m/s over 0.1 s, compensates the initial gravitational load and reflected
rotor inertia, and applies reel-speed and motor torsional damping feedback.
The source-bound campaign runs through 0.15 s with tighter solver tolerance and
half the controller step. Its body-speed acceptance interval is 0.09–0.11 m/s;
its intended final upward displacement interval is 7–13 mm.

This exposes an important distinction: some early retrieval stretches the
cable/receiver while the body is still accelerating. A quiet or accurately
controlled reel speed does not imply an accurately controlled body speed.
The original policy and its acceptance criteria are retained unchanged.

The retained `work/r13-retrieval-campaign-v1` **fails body-speed acceptance**.
At 0.15 s the body has risen 8.57245 mm but travels upward at 0.144571 m/s,
outside 0.09–0.11 m/s. Material retrieval speed is only 0.082073 m/s at that
instant: the load and reel are not moving together as a rigid system.
Energy, electrical envelope, clutch state and all declared numerical-refinement
checks pass. Tightening the solver changes the complete state by 1.57e-11;
halving the controller step changes final body speed by only 1.32e-6 m/s.
This identifies a reproducible control outcome, not a solver-convergence fix.

## Body-aware policy and independent reduced reference

`body_motion_controller.py` derives a two-mass linear reference: reflected
winch/motor inertia drives a spring/damper connected to the supported body.
Cable and receiver compliance are combined in series; the receiver damper is
reduced through the series stiffness at low frequency. This approximation is
used to design the controller, not to replace the nonlinear simulation.

The reference solves the compliance equation

```
C * extension_rate + K * extension = body_mass * body_acceleration
```

for a smooth prescribed body trajectory. It includes the resulting winch
motion and acceleration in feedforward. A continuous linear-quadratic regulator
adds feedback from winch displacement/speed and body displacement/speed.
Weights are specified through explicit 10 mm position, 0.1 m/s speed and 100 N
force scales. Five unit tests check the reference against independently
assembled plant equations, stabilizing poles, initial/final conditions, ramp
continuity and invalid parameters.

`body_retrieval_reference.py` applies this controller to the full nonlinear
current/cable model. It uses a 0.2 s ramp to 0.1 m/s and continues to 0.3 s,
with final targets of 20 mm rise and 0.1 m/s upward body speed. Declared
acceptance errors are 1 mm and 0.005 m/s, respectively. Timestep and solver
checks have separate physical-unit thresholds.

The baseline body-aware run reaches 20.076439 mm rise and 0.100291 m/s at
0.3 s. Its largest sampled position/speed tracking errors over the trajectory
are 0.315577 mm and 0.004449 m/s, and peak modeled current is 112.490289 A.
The complete three-run campaign, rather than this single run alone, determines
whether its declared refinement checks pass.

The complete `work/r13-body-retrieval-campaign-v1` now passes every declared
check with unchanged sources. Tightening the solver changes the complete state
by 1.15e-10. Halving the controller step changes final body height by
0.560 micrometres and body speed by 1.06e-5 m/s. Current, bus, battery current
and clutch-state checks also pass their explicitly provisional envelopes.
This is a 0.3 s vertical translating-load result, not a full travel or spatial
mesh-convergence qualification.

`work/r24-tracking-parameter-checks-v1` separately checks 81 reduced linear
parameter combinations. All have stable unsaturated feedback poles and satisfy
the reference equations within normalized residual 3.07e-13. However, the worst
combination requires 7,684.776 N additional feedforward force. This is **not**
an 81-case nonlinear or hardware-feasibility pass: force/current limits must
constrain the achievable trajectory for each design.

The profile and controller both change. This is an engineering alternative,
**not a matched ablation proving how much improvement came from feedback
versus the gentler trajectory**. The original faster-profile failure is not
retrospectively passed.

## Reproduction

```powershell
.venv-r39-check/Scripts/python.exe scripts/run_retrieval_campaign.py --output work/new-reel-tracking
.venv-r39-check/Scripts/python.exe scripts/run_body_retrieval_campaign.py --output work/new-body-tracking
.venv-r39-check/Scripts/python.exe -m unittest scripts.test_retrieval_reference scripts.test_body_motion_controller scripts.test_body_retrieval_reference
```

## Remaining boundaries

The controller observes exact simulated body position and velocity. A real
sensor/estimator implementation is not yet specified or qualified by this
experiment. The receiver is pre-attached and linear, the body does not rotate,
and no guide clearance, moving harness, dual-line sharing, long-duration
thermal behavior or physical validation is inferred. The R13 spatial transport
and body/guide integration work remains open, as do full launch-to-stop and
hardware-evidence gates.
