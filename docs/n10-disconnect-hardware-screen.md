# N10 disconnect: real-part compatibility screen

30 September 2026. This is a decision checkpoint, not a selected replacement.
The current supported service runtime still has ideal commanded 120 Nm clutch
capacity; the output disconnect is not yet physically qualified.

The public [Miki Pulley 101 specifications](https://www.mikipulley.co.jp/en/electromagnetic-clutches-brakes/onclutches/flange/101)
provide friction-clutch torque, inertia, mass, power and response data. The
80 Nm size is below the current 120 Nm capacity assumption. The 160 Nm size
weighs 9.3 kg, consumes 45 W at its nominal coil condition, and lists 0.13 s
torque decay. Its smaller rotating half has 0.0137 kg m2 inertia. Dynamic torque
is specified at 100 rpm relative speed, not every slip speed or thermal duty.

The [546 tooth-clutch specifications](https://www.mikipulley.co.jp/en/electromagnetic-clutches-brakes/onclutches/tooth/546)
offer a 250 Nm comparator at 3.9 kg, 0.00185 kg m2 for its smaller rotating half
and 1,500 rpm maximum rotation. Its 0.09/0.08 s pickup/release values are
unloaded stationary references. Tooth engagement needs speed and alignment
conditions; this is not a friction synchronizer or torque limiter.

## Reproducible necessary bounds

`python -m scripts.n10_disconnect_screen --output FRESH_DIRECTORY`

The input file is `simulation/configs/n10-disconnect-comparators.json`.
Eighteen pointwise cases cover three parts, 13/15 m/s line speeds and
0.04/0.05695392875/0.075 m radii. They are deliberately not a changing-radius
trajectory. Tests independently check rpm, kinetic energy, radius scaling,
invalid inputs, artifact serialization and the distinction between screening
and feasibility. Seven tests pass in `work/n10-disconnect-screen-tests-v1`.
Results are in `work/n10-disconnect-screen-v1`.

None is a drop-in replacement for the old 0.75 kg total hub/bearing/disconnect
allocation and 0.00075 kg m2 retained interface inertia. At 10 m/s and 50 mm
radius, the large friction comparator's smaller half alone stores 274 J,
259 J above the old interface assumption. Two clutches add at least 17.1 kg
against the old two interface allocations, before replacement supports/hubs.
The tooth comparator already exceeds 1,500 rpm at 13 m/s even at 75 mm radius.

These failures reject those **drop-in substitutions**, not every possible
machine. The smaller rotating-half assumption is optimistic: actual mounting,
hubs, bearings, open drag, balance, residual coupling and shaft loads can worsen
the result. Catalogue timings are not first-order time constants and must not
be silently substituted as such. No price or cheapness claim is supported.

## Next decision

Keep the current service bench explicitly conditional while finishing its
guard/fault verification. Before closing D.2, compare a speed-rated low-inertia
output dog/tooth disconnect with a separately accounted synchronizer, versus
a complete friction-clutch package. Include physical engagement permissives,
loaded release behavior, actuator supply/stored energy, retained launch inertia,
new mass/geometry and power-loss behavior. A custom mechanism is a candidate,
not a measured rating or a reason to omit these checks. Re-run affected launch
and whole-device bounds before promoting it to the reference package. Moving
the disconnect upstream is not a free fix: it retains gearbox inertia during
launch and changes the previously tested topology.

No runtime/model source was changed by this screen; the current frozen service
campaigns remain attributable to their own model. N09, N10 and N18 remain open.

## Additional speed-rated tooth comparator

The one-page [Ogura MZ datasheet](https://ogura-clutch.com/files/pdf/MZ1.pdf)
was downloaded and visually inspected, including its units and drawing.
MZ16D lists 118 ft lbf static torque (approximately 160 Nm), 3,500 rpm allowable
rotation but only 26 rpm maximum engagement speed, 8.8 lb mass (about 3.99 kg),
15.3 kg cm2 armature inertia (0.00153 kg m2), 35 W coil power and 100 ms
pickup/release. These timing values do not establish loaded response bounds.

Its separate input is `simulation/configs/n10-ogura-disconnect-comparator.json`.
It survives the 120 Nm / 13 m/s screen at 40 mm radius but not the old interface
mass/inertia allocation. This is a more relevant candidate for further
geometry/launch-work evaluation; it has not been inserted into the simulation.
The new screening receipt is `work/n10-ogura-disconnect-screen-v2`. The first
conversion test caught a sub-micro-Nm transcription error; v1 and that failing
test receipt remain retained. Explicit unit conversions now pass in the eight
test v3 receipt. More digits in converted values do not imply that much
catalogue or measurement precision.

## Fit in the actual latest swivel package

The same primary drawing has now been checked against
`work/n09-swivel-owned-package-v3/input.json`, not the old narrow-drum layout.
MZ16D's P+L+Q axial envelope is 87 mm and its main body diameter 110 mm; the
asymmetric torque arm extends farther radially. The bare gap from the drum's
upper axial face to the limiter's lower face is only 57 mm. At least 30 mm
additional axial room is required before any adapter, support or clearance.
The 35 mm bore is an output-shaft interface, not confirmation of the bought
motor's shaft. No mounted assembly or compatible custom shaft is inferred.

Replacing both old combined 0.75 kg interface allocations with the bare
catalogue units gives a **61.69770 kg equipment lower bound**. Retaining the
old total allowance as separate supports gives a 63.19770 kg scenario, not an
upper bound: that allowance is not a designed bearing/adapter/synchronizer.
Two energized coils require 70 W (4.2 kJ over 60 s), before supply losses.

For the actual 45.5 mm single-layer rope-centre radius, 13 m/s corresponds to
2,728.37 rpm, within the catalogue's rotation rating. The armature alone adds
31.84 J against the old interface-inertia assumption at that instantaneous
speed. Keeping the old inertia as additional support/hub inertia instead adds
62.45 J. These are pointwise spin-energy differences, not a recomputed launch
trajectory or a claim that an assumed 500 J launcher now suffices. The upstream
rotor also adds 0.00213 kg m2 and must not disappear from retrieval dynamics.

Eleven focused tests pass in `work/n10-disconnect-fit-tests-v1`; exact gap,
mass, coil and radius-dependent calculations are in
`work/n10-disconnect-fit-screen-v1`. No runtime was changed. A proposed axial
relocation would require renewed frame/guard/harness clearance and connection
checks; simply growing the interface proxy would collide with the limiter.

The catalogue unit is power-engaged. Its loss-of-power opening behavior must
be included before substituting it for the current ideal engaged clutch in
the power-loss traces; the timing table does not guarantee loaded release.
The brake remains downstream. An interlock that closes only the brake does
not, by itself, establish the timing/order of both mechanical load paths.

An additional [custom dog geometry screen](n10-custom-dog-screen.md) now
retains explicit mass/inertia, phase and necessary stress bounds. Two of 16
material/load-sharing hypotheses fail even its limited yield-ratio screen.
Its 1.41649 kg subtotal includes an unrealized actuator allowance and is not
a selected lighter replacement. No runtime or package promotion is credited.

## Installation manual audit

The [MZ family installation manual](https://ogura-clutch.com/files/pdfIMP/MZ.pdf)
was downloaded and pages 1-3 visually checked against the specific MZ1 sheet.
It warns that stationary engagement can leave teeth incompletely interlocked.
Thus neither the existing near-zero-speed guard nor an elapsed pickup timer
establishes positive engagement. Full engagement needs a physical model and
confirmation before load transfer; misalignment must inhibit transfer.

The package must also account for customer-supplied output bearings, alignment,
axial retention and the field restraint. Bare-part mass is not assembly mass.
The family manual's generic 30 rpm guidance does not replace the specific
26 rpm MZ16D limit. Its resistance table has a conflicting DC90V label; the
specific sheet explicitly says DC24V. Keep that discrepancy visible, not an
invented 90 V coil or a claimed corrected manufacturer document.

The source PDF/hash and audit are retained in
`work/n10-disconnect-installation-source-v1`. No tooth count, coil inductance,
force-gap curve or loaded switching bound was supplied by either inspected
sheet. The historical periodic cam/double-well reference in
`simulation/src/odm_sim/r13_positive_clutch_reference.py` is reusable as an
energy-consistency oracle, but its provisional geometry/latch cannot be
relabelled as this commercial clutch. Simulation must expose those missing
parameters and uncertainty instead of inventing a catalogue-calibrated model.
