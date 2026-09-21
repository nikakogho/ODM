# R24 person-aware rotating motion

This campaign is distinct from the 160 kg lumped-carrier controller. It uses
40 kg dry equipment, a separate 120 kg two-segment person, and two explicitly
located compliant straps. Distributed cable, rotating equipment, actual motor
current and joint/strap forces are integrated together. The ideal fixed anchor,
body inertias, strap stiffness, preload and dimensions are still assumptions.

## Controller and prospective checks

The controlled observation is the **person root's vertical position and rate**,
not equipment position. The reduced controller design puts cable and strap
compliance in series, reflects rotor inertia and includes equipment mass on the
drive side. This reduction computes a command; it does not replace any plant
forces. Four focused tests check mass accounting, equilibrium current,
observation indexing, non-mutation, bounds and rejected unsupported geometry.

The command retains the 0.2 s ramp and 0.1 m/s reference, with deceleration
starting at 0.3 s. The short 0.1 s campaign does not assess stopping. The full
0.7 s campaign must independently check person, equipment and payout speeds
below 1 mm/s at the final endpoint. Those are engineering test criteria, not
human exposure limits. The prospective tracking budget is 3 mm, looser than
the lumped-carrier test because the explicit compliant suspension is now part
of the controlled plant. Errors are reported, not concealed by that budget.

Each campaign runs 8 and 16 cable cells at tolerance 1e-7, and a 16-cell 1e-8
temporal reference. It checks energy, actual current, clutch reactions, cable
closure and taut straps in addition to vertical motion. A separate saved-trace
audit checks **all three root coordinates and every segment rotation/rate**,
with dimensional error budgets and strict matching clocks. Three fault-injection
tests ensure lateral/rotational disagreement or truncated traces cannot pass
because the vertical endpoint looks right.

## What this still does not establish

This is continuous exact-state feedback, not sensor-based control. It starts
already supported and preloaded; there is no launch/capture or brake handover
in this campaign. A rotating segment model is not calibrated anatomy. Strap
tension is not tissue pressure, and a small vertical error does not establish
acceptable attitude, comfort, fit, fall-arrest loading or physical safety.
The separate trace audit reports lateral and rotational motion so these cannot
be mistaken for controlled degrees of freedom.

Evidence paths: `work/r24-person-controlled-start-v1` (running when this
protocol was written); later outcomes must be recorded below without rewriting
the original receipt or prospective criteria.

## V1 outcome and monitor diagnosis

The 0.1 s V1 campaign **failed its closure gate**; all other declared gates
passed. Fine-grid person rise is 1.3733 mm, equipment rise 4.1822 mm, and maximum
saved tracking error 0.1892 mm. Actual current remained below 83.49 A in the
monitored evaluations. The full-person trace comparison passes its dimensional
spatial/temporal checks but correctly retains the failed parent verdict.

The failed quantity was cable geometric closure, **not joint closure**. The
monitor took a maximum over every right-hand-side evaluation, including the
deliberately off-manifold finite-difference states used to form a Jacobian.
Its reported value was approximately 1e-6 m. Independently recomputing closure
on every saved physical state gives at most 4.45e-16 m. Perturbing only carrier X
by the Jacobian's 1e-6 m test step reproduces the apparent 1e-6 m violation.
Two tests verify that distinction, including a rotated off-center outlet.
Evidence: `work/r24-person-closure-diagnosis-v1`.

This diagnosis does not retroactively pass V1. The next run must monitor all
accepted solver states, excluding Jacobian probes, and retain the original
1e-9 m geometric budget. No force, tolerance or controller change is justified
by this instrumentation error. The accepted-step monitor remains to be added.

## V2 corrected monitor and unchanged-trajectory check

V2 now passes all 14 gates and 13 tests. Cable closure is checked at every
accepted solver state, not at Jacobian probes. The numerical budget remains
1e-9 m. The coefficient-cache candidate is enabled, and every saved physical
state is **exactly equal** to V1 at all three mesh/tolerance settings. Neither
the forces nor the original failed receipt were changed.

The independent `work/r24-person-start-trace-v2` audit also passes, including
all root coordinates and segment rotations/rates and three fault-injection
tests. Maximum mesh differences are 2.04e-8 m in root position and 5.24e-10 rad
in segment rotation coordinates. This remains 100 ms startup, not stopping.
The fresh full 0.7 s campaign is `work/r24-person-controlled-stop-v1`.

## Full rise and motor-supported stop (21 September)

The 0.7 s campaign passes **14 gates and 13 tests**, with unchanged sources.
The person rises **29.9178 mm**; endpoint vertical speeds are -0.6073 mm/s
for the person and -0.9707 mm/s for the equipment, with +0.7916 mm/s payout.
Maximum saved tracking error is 0.3984 mm. Mesh differences in person position
and speed are 3.28e-7 m and 1.22e-6 m/s, respectively. Actual current and
clutch-capacity gates pass, straps stay taut and accepted-state cable closure
remains within the declared 1e-9 m budget.

The independent `work/r24-person-stop-trace-v1` audit passes all five gates
and three tests across every saved root coordinate and segment rotation/rate.
The person's final **total** root speed is 0.6214 mm/s, not just its vertical
component. Maximum transverse motion is 0.0582 mm and maximum segment rotation
coordinate magnitude is 0.001082 rad. These are reported motion, not validated
comfort or anatomy limits.

The motor still carries about **64.3 A** at the endpoint. This is a passed
motor-supported stop, **not a brake-only hold**. The equipment/person speed
curves differ while the compliant straps load and rebound. The inspected
figure is `work/r24-person-stop-visual-v1/person-motion.png`; it uses actual
saved states and labels the ideal anchor and assumed geometry explicitly.
