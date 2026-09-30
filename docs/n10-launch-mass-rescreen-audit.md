# N10 whole-package and launch-screen audit

## Decision

Do not reject the current launch route using the old N02/N03 additive
"necessary launch-energy bound". That label is incorrect for an initial-speed
requirement followed by a later height requirement. Preserve the historical
numbers, but withdraw the necessary-bound interpretation and any rejection
based only on that sum. This correction does **not** establish launch feasibility.
N06 remains evidence for its earlier reduced package only, not the current
armature, single-layer store, traverse, swivel or physical brake/disconnect.

## Exact counterexample

N02 adds projectile/rotor kinetic energy at the requested speed, drag work
across the whole range, and projectile gravitational energy at final height.
A concurrent endpoint-speed-and-height demand could justify that sum. The
programme used it alongside an initial ballistic-speed requirement without
requiring that speed at the receiver.

Give a 1 kg projectile 10 m/s initial upward speed and a freely paying-out
rotor with 1 kg equivalent line-coordinate inertia the same line speed.
Initial energy is 100 J. Thereafter a massless unilateral cable goes slack:
the rotor pays out at 10 m/s while the projectile follows a parabola. At the
5.09684 m apex, projectile potential is 50 J and rotor kinetic energy is 50 J.
Total remains 100 J; tension is zero and paid length minus height is nonnegative
throughout. The old sum is 150 J and falsely rejects a 100 J energy budget.

This is a post-launch analytical limit, not a fabricated launcher, massive-rope
model or new flight integrator. Initial-state preparation is outside its
interval; adequate finite line for 10.19368 m payout is assumed. Full-range
drag also cannot simply be added to a speed achieved earlier: losses must be
associated with the actual state/time.

`work/n10_launch_screen_audit.py` checks 101 exact states and three scaled
cases. Maximum nominal energy discrepancy is 1.42e-14 J. Five focused tests
pass in 0.178 s with unchanged sources. Receipts:
`work/n10-launch-screen-audit-tests-v1`, `work/n10-launch-screen-audit-v1`.

The legacy executable remains source-frozen during the active common service
campaign. Do not use it as a current launch rejection gate. A subsequent source
change must make phase distinctions explicit and preserve historical receipts.

## Current inventory consequences

The package snapshot is **66.743002 kg**, including initial gas and incomplete
support allowances. It misses the provisional 40 kg target. This is not a
complete manufactured mass or confirmed cost. The 120 kg person stays separate.
At the single-layer rope-centre radius 45.5 mm, algebraic coordinates give:

| One-line angle from vertical | Static tension | Static drum torque | Torque at 0.5 m/s2 vertical acceleration |
|---|---:|---:|---:|
| 0 degrees | 1831.95 N | 83.35 Nm | 87.60 Nm |
| 30 degrees | 2115.35 N | 96.25 Nm | 101.15 Nm |
| 45 degrees | 2590.77 N | 117.88 Nm | 123.89 Nm |
| 60 degrees | 3663.90 N | 166.71 Nm | 175.20 Nm |

These omit drivetrain losses, rotational acceleration and body moments.
The 60-degree one-line coordinate already exceeds the 142 Nm gearbox screen
statically. The 45-degree acceleration coordinate exceeds the ideal 120 Nm
clutch command, although not the catalogue clutch's static rating. Changing
the command cannot qualify the physical clutch. Equal two-line sharing is
only a comparison coordinate, not an achieved control result. Ideal vertical
power at 0.5 m/s is about 916 W before losses.

## Launch consequence without a false verdict

Drum, disc and bare output armature contribute 0.008933155 kg m2. The upstream
clutch rotor is excluded under the explicit open-disconnect topology. Output
support, guide and traverse inertia cannot simply vanish.

At hypothetical concurrent 13 m/s projectile/line speed, these known rotors
plus the 0.8 kg projectile need 432.22 J with no wound rope. Including 0.30 kg
wound rope gives 457.57 J. Adding the old **unmeasured** support inertia of
0.00075 kg m2 gives 488.18 J in the fully wound coordinate. Erroneously adding
the later 8 m projectile potential would give 550.96 J for that coordinate.

Neither 488.18 J nor its difference from 500 J is a mission margin. Actual
exit inventory/speed, stroke, slack/stretch, guide/traverse loads, air drag,
recoil and residual brake drag must be solved together. The script reports
separate coordinates and `launch_feasible: null`. No hypothetical 500 J
launcher or lighter custom disconnect is promoted to available hardware.

## Next use

The evening whole-package admission screen is now executable in
`work/n10_whole_package_decision.py`, with 144 person/angle/sharing/acceleration
coordinates and source-bound output `work/n10-whole-package-decision-v1`.
Fifteen selected decision, sampling and release-window tests pass in 2.439 s.
The same incomplete 66.743 kg inventory clears the ideal vertical 120 kg +
0.5 m/s2 coordinate at 87.602 Nm; its ideal 120 Nm angle ceiling there is
43.112 degrees **before** losses and rotating acceleration. Neither the
40 kg target nor cheapness/complete-fit claims pass. The equipment envelope
is 0.700 x 1.235 x 0.836 m. One-line 60-degree gearbox and 45-degree accelerating
command conflicts remain. The reference is retained for diagnosis, not selected
for manufacture. Existing heavier electric-brake comparators remain rejected.

The current-input mission adapter uses an explicitly labelled sealed-inventory,
equivalent-one-cell reduction in N04; it retains the original package and every
mass, including initial gas, rather than substituting a larger person. It cannot
enable flowing air or separately moving guide owners under this reduction. Its
first test receipt retains a real rotor-ownership rejection: the new clutch
input rotor was initially added to mechanics but not the electrical gear model.
Both owners must agree before any mission is run. This reduced mission does not
replace the still-open physical air/clutch/guide joins.

1. Retain the active supported finite-battery/brake campaign unchanged.
2. **Completed separately from frozen runtime dependencies:** correct the N02
   phase formula and terminology, with regression of this false-negative
   reasoning. The new 864-coordinate screen has zero all-target survivors and
   47 excluding provisional mass; old receipts are unchanged. See
   [the executable correction](n02-whole-device-screen.md). This remains a
   hypothetical inventory envelope, not the updated package's flight result.
3. Reuse N06 for the updated launch slice after current rotor/store ownership
   is joined. Do not bypass N04's variable-gas ownership guard or substitute
   a heavier person for equipment mass.
4. Feed actual outcomes into N15; change unbought parts/topology if necessary.
   Numerical precision cannot fix missing torque, work or a wrong load path.
