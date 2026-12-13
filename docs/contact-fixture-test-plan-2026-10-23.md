# First physical experiment: contact and harness load path

**Decision: take the fixed-roller, four-strap candidate to an instrumented,
unoccupied fixture. Stop expanding the full simulator before this experiment.**

This package defines what to test and what measurements would reject it.
It does not establish member strength, passive stability, human fit or a
manufacturable wearable. The next external step is to have a mechanical test
facility inspect its available rig and the proposed interfaces, finalize the
fixture construction and run the staged test below. A ready-to-use
[facility brief](contact-fixture-lab-brief-2026-10-23.md) accompanies this plan.
Nothing has been purchased, fabricated or physically tested.

## The question

Can **real tension straps, a back contact and fixed wall rollers** carry the
required loads without hidden support, unstable rotation, excessive movement
or strap migration? This is the missing physical fact behind the previously
successful idealized pad simulations. An instrumented dummy can answer the
load-path question; it cannot answer comfort, anatomical pressure or human control.

Two separate bodies are essential: a 60–120 kg person surrogate and a
66.743 kg equipment assembly. Joining them rigidly would bypass the question.
The 66.743 kg is a deliberately retained load comparator, not a mass budget
for a finished product. It includes the moving fixture, rollers, load cells,
connectors and ballast on that body. Likewise, the person surrogate's hardware
counts toward its mass. Weigh each assembly and locate its COM; add ballast
only after subtracting the fixture mass. If it is already heavier, calculate
the measured case rather than recording a fictional 66.743 kg.

## Candidate and geometry

![Calculated fixture and load distribution](../work/contact-fixture-v2/fixture.png)

Coordinates are metres: **X lateral, Y up, Z towards the wall; wall Z=0**.
Y=0 is the initial person-surrogate COM, not the floor. Place the surrogate
just above an independently designed catch arrangement. Depending on the
surrogate height, the anchors will be roughly 2–2.5 m above the floor; this is
a body-scale laboratory fixture, not a desktop prototype.

| Item | Position (X, Y, Z), m | Implementation to be tested |
| --- | --- | --- |
| Person surrogate COM | (0, 0, -0.45) | Separate secured ballast body; nominal ballast enclosure 0.30 m wide, 0.20 m deep, Y=-0.45 to +0.55; side attachments extend to X=+/-0.20 |
| Equipment COM | (0, -0.10, -0.65) | Ballasted carrier behind surrogate; actual COM measured |
| Two lifting eyes | (+/-0.355, 0, -0.57) | On carrier; neither line terminates on the person body |
| Two fixed rig anchors | (+/-0.5525, +1.50, -0.285) | Known laboratory supports; no projectile anchors |
| Two lower strap branches | Person (+/-0.20, -0.30, -0.45) to carrier (+/-0.20, +0.35, -0.65) | Real webbing branches and actual adjusters/terminations; record identity and installed length |
| Two upper strap branches | Person (+/-0.20, +0.30, -0.45) to carrier (+/-0.20, +0.65, -0.65) | Independent of lower branches; tension only |
| Back contact | (0, 0, -0.55) | Instrumented low-friction back roller, acting on surrogate's rear face; no assumed vertical support |
| Four wall contacts | (+/-0.40, -0.20, 0), (+/-0.40, +0.55, 0) | Two fixed rows; roller axes parallel to X; side arms pass outside the surrogate |

The back roller is deliberately a fixture contact, not a comfort pad. The
surrogate strap locations are structural load-introduction locations, not
anatomical harness attachment recommendations. Use actual webbing and fittings
so extension, seating and migration can be observed. Clearances and real
fitting dimensions must be checked on the assembled fixture.

The nominal support-line centre passes about **27 mm laterally outside the
upper side-arm centreline** at Y=+0.55. Check the actual arm, roller bracket,
sensor and line envelopes; require at least 10 mm clear space over the intended
travel and measured alignment uncertainty. If it cannot be obtained, widen
the symmetric arm spacing and issue a recorded geometry revision before testing.
The strap routes also need clear space beside the narrower ballast enclosure;
do not let an unmodelled rubbing surface replace a straight tension branch.

The wall rollers' **contact points**, not axle centres, have the coordinates
above. An 80–100 mm diameter roller is a packaging starting point; its centre
lies one radius behind the wall. The contact and bracket assemblies require
appropriate rated bearings, axles and connections. No material section,
bolt size or unverified consumer wheel is prescribed by these calculations.

Both wall rows are physically attached to the carrier. Their force sharing
follows balance and compliance; there is no active contact-point positioning.
There are no guide rails, person/chassis hinge, ground support during the
measurement window, or credited forces from a safety tether.

## What the calculations establish

The independent static model solves force and pitch balance for **each body**,
then reconstructs all three force and moment components from individual
branches. It includes actual strap directions and nonnegative contact forces.
It does not assume strap stiffness or solve passive stability.

| Person kg | Each support line N | Each lower strap N | Each upper strap N | Back normal N | Low / high roller row total N |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 60 | 637.9 | 200.1 | 118.6 | 235.4 | 148.9 / 87.3 |
| 90 | 788.8 | 300.1 | 177.9 | 353.0 | 142.8 / 149.3 |
| 120 | 939.8 | 400.2 | 237.2 | 470.7 | 136.7 / 211.3 |

At fixed geometry, the equilibrium equations are linear with an affine mass
input. The endpoint-positive force solution therefore remains positive through
the continuous 60–120 kg interval **in this model**. A 61-point check agrees
with interpolation to 9.1e-13 N. This says nothing about body shapes or real fit.

Sixteen declared geometry corners also pass: 60/120 kg, anchor height
1.25/1.75 m, and +/-25 mm fore-aft COM changes on each body. Nine additional
quasi-static positions cover 0/25/50 mm rise at 60/90/120 kg under fixed anchors.
These are separate screens, not a simulation of movement or a complete
uncertainty envelope. The least-loaded roller row carries 13.14% of wall normal,
above the predeclared 10% minimum. Individual left/right shares are symmetric
assumptions that the experiment must check.

**Why not feet first?** The fixed-foot comparator cannot balance at all three
tested masses with its fixed pickup. Even allowing a different pickup position
for each mass, the 60 kg case needs **-44.1 N in the lower strap pair**: an
impossible pushing strap. Its whole-body balance alone would conceal this.
This rejects that particular foot/strap arrangement, not all feet-assisted
designs. The roller arrangement is the more informative first physical test.

The new fixture is independent of E04 dynamics. Similar line loads do not
validate the old trajectory. The 120 kg E04 power-loss comparison remains
failed, and this experiment neither tests nor repairs its brake system.

## Loads to give the fixture engineer

These are **calculated service loads**, not working-load ratings, proof loads
or an assigned safety factor. Actual member sections, connections, restraint,
failure cases and installation must be engineered for the assembled fixture.

| Interface | Largest calculated load in the declared screens | Planned experiment stop threshold |
| --- | ---: | ---: |
| Each support line, at carrier eye | 0.951 kN (rounded up) | 1.20 kN |
| Each lower strap branch | 0.459 kN | 0.60 kN |
| Each upper strap branch | 0.302 kN | 0.60 kN |
| Back normal | 0.501 kN | 0.70 kN |
| Each wall roller, symmetric assumption | 0.146 kN | 0.25 kN on any measured roller |

Stop thresholds are prospective experiment limits, **not evidence that the
hardware can withstand them**. The facility must approve the installed
assembly to the applicable loads; a lower permitted limit takes precedence
and must be recorded before the run. Do not execute an intended case if its
predicted loads exceed that permitted envelope.

At 120 kg nominal, total suspended weight is **1.831 kN**. Each carrier eye sees
(+/-120.6, 915.7, 174.0) N. Relative to an illustrative bracket root
(+/-0.20, 0, -0.65), its moment is
(-73.3, -/+17.3, +/-141.9) Nm, magnitude **160.7 Nm**. Thus a satisfactory
rope rating does not size the wing bracket. The source JSON supplies the full
individual load vectors for all cases. The entire rig also carries hoist and
line dead weight; those are additional to the carrier-eye values.

The lab must address off-axis loads, installation, foreseeable uneven load
sharing, a caught falling body and all load-bearing fittings. Catch loads are
not inferred from the static values or from a guessed multiplier. No deliberate
drop, line release, single-line lift, powered failure or human loading is in
this first experiment. HSE's planning guidance is a useful primary reference
for competent planning, strength/stability and positioning; local requirements
depend on the actual test location. [HSE](https://www.hse.gov.uk/work-equipment-machinery/planning-organising-lifting-operations.htm)

## Equipment and measurement specification

Prefer a facility's existing rated test frame, ballast and instrumentation.
This is a quotation/availability list; no complete cost or delivery date is
known and no mass/cost ceiling has been invented.

| Quantity | Item | Required purpose / measurement range |
| ---: | --- | --- |
| 1 | Rated load frame and instrumented flat wall panel | Two explicit anchors plus wall reactions; adequate stiffness and independent catch paths |
| 2 | Controlled load applicators / manual hoists | Offboard; approved for the actual direction and geometry; nominal 0.25 t class is an availability example, not assembly approval |
| 1 + 1 | Person surrogate and carrier, secured ballast | Measured totals 60–120 kg and 66.743 kg; independently measured COM |
| 4 | Real adjustable webbing branches and load-bearing terminations | Specimen identities, installed lengths, material/condition and fitting data recorded |
| 4 + 1 | Fixed wall rollers and back roller | Rolling/friction measured; no guide rail allowed to carry unmeasured loads |
| 2 | Main-line force channels | 0–5 kN; installed uncertainty target <=2 N in the test range |
| 4 | Strap force channels | 0–1 kN each; uncertainty <=2 N |
| 8 | Two components at each wall roller | Normal and vertical shear; +/-0.5 kN each; uncertainty <=1 N |
| 2 | Back-contact force components | Normal 0–1 kN, vertical shear +/-0.5 kN; uncertainty <=2 N |
| 2 | Independent catch-path force channels | Capacity selected with catch design; verify unloaded reading within 5 N during accepted data |
| 1 | Synchronized logger | At least 18 force channels, >=100 samples/s/channel, saved raw data and calibration IDs; unsuitable for certifying fast brake transients |
| 2 | Orthogonal cameras / displacement measurement | Track both bodies, all strap endpoints, wall contacts and catch clearance; target position uncertainty <=2 mm, angle <=0.5 degree |
| 1 | Mass and dimensional measurement set | Mass uncertainty <=0.1 kg; initial COM/anchor/end-point survey recorded |

Commercial examples exist: CMCO lists Yalehandy 250–500 kg lever hoists, and
HBK's S9M datasheet lists 0.5, 1, 2 and 5 kN force transducers among its ranges.
These are examples for a lab to match against its inventory, not selected
purchases. A single-axis S9M is not a two-axis roller transducer; a suitable
instrumented mount or multi-axis sensor is needed for those channels. Sensor
range or catalogue accuracy does not establish installed system uncertainty
or authorize it as a lifting accessory.
[CMCO](https://www.cmco.com/en-gb/products/hoisting--lifting-equipment/manual-hoists/lever-hoists/yalehandy-ratchet-lever-hoist/),
[HBK datasheet, 20 March 2025](https://www.hbm.com/fileadmin/mediapool/hbmdoc/technical/B03096.pdf)

## Staged procedure and decisions

The facility's responsible engineer owns the construction and lifting method,
including the independent catches and exclusion area. The following defines
the experiment, not a substitute site operating procedure. Operator forces
from manual levers must be absent during each accepted stationary window.

1. **Survey while supported.** Weigh the bodies; record COM, geometry, sensor
   IDs and calibration. Check clearances and secure every ballast item.
   Build the measured-input prediction before inspecting loaded-force results.
   Geometry changes create a new case version; do not tune recorded coordinates
   to make measured forces agree. Zero sensors with the specimen appropriately
   unloaded, then check the complete force measurement chain against traceable
   references. Confirm catch/handling supports are distinguishable in the data.
2. **Transfer load gradually at 60 kg.** Use the facility's approved means of
   unloading the handling support in stages. Partial-transfer data are not
   equilibrium passes. Establish a fully supported-by-lines-and-rollers state
   only just clear of the handling support, with independent catches available.
   If it cannot settle without intervention or a taut stabilizing line, reject
   it. No operator should hold the surrogate or carrier to make it balance.
3. **Hold for 120 seconds.** At 60 kg, then 90 kg, then 120 kg, collect a full
   stationary record. Unload to change ballast and re-establish measured COM.
   Repeat each mass's load/unload/hold cycle three times. Advance only after
   all acceptance conditions below pass; retain all failures.
4. **Only after static acceptance, traverse 50 mm.** At each of 60/90/120 kg,
   make one slow, controlled 0–25–50–0 mm sequence, with stationary 30-second
   windows at 0, 25 and 50 mm. Target travel <=5 mm/s, governed by the facility's
   actual equipment. Keep the independent catch arrangement effective through
   the whole travel. Record line forces and geometry throughout. Do not add
   a guide to suppress rotation or tune an ODM controller during this test.

**Acceptance for each stationary window (research criteria, not human ratings):**

- Both bodies remain unsupported by the floor, handling frame or catches;
  each catch channel is <=5 N above its verified zero/uncertainty bound. Any
  other touching cable, hose or fixture must be measured or removed from the
  accepted load path. No unexplained external reaction receives credit.
- Both roller rows carry >=10% of measured total wall normal, every roller
  remains in compression above 5 N, all straps remain tensioned, and left/right
  force imbalance within each nominally symmetric pair is <=10% of pair total.
- Each steady main-line/strap/normal load agrees with the **measured-geometry**
  prediction within the greater of 10 N or 10%. Demonstrate installed
  measurement uncertainty below half the applicable acceptance band; otherwise
  the comparison is inconclusive, not a pass.
- Using measured forces, positions, masses and directions, each body's force
  balance closes within max(10 N, 3% of that body's weight), and its pitch-moment
  balance within 10 Nm. Check lateral asymmetry separately; this first physical
  comparison is not a validated full six-axis contact model.
- Total vertical wall reaction is <=2% of total weight in magnitude; back
  vertical reaction is <=2% of person weight. These limits test the proposed
  low-friction topology. Exceeding them calls for a measured-friction model or
  different contact design, not silently crediting extra support.
- During the final 90 seconds of a 120-second hold, relative body movement
  and strap-end migration are each <=5 mm and pitch/roll drift <=2 degrees.
  Across three repeat cycles, steady loads agree within the same 10 N / 10%
  band. For 30-second traverse stops, apply the drift checks to the final
  20 seconds. Record transients, but do not compare them to a static prediction.

**Immediate stop:** any listed force threshold, visible damage, progressive
slip, unexpected rotation, lost contact, a strap going slack, catch engagement,
sensor saturation/dropout, or a need for manual stabilization. Follow the
facility's preplanned supported unloading procedure; do not re-tension fittings
under a suspended specimen. One failed stage ends advancement for that setup.

## What happens after the result

- **Pass:** the specific dummy load path earns a measured stiffness/friction
  model and the next low-speed driven fixture experiment. It does not earn a
  person, launcher, full 0.5 m mission or a new brake qualification.
- **Statics disagree:** use the force balance to locate the missing contact,
  geometry error or parasitic restraint. Recompute once with independently
  measured inputs; preserve the original result. Do not tune unmeasured stiffness.
- **Slip, tipping, excessive deformation or migration:** change the mechanical
  contact/harness arrangement before writing another high-fidelity simulation.

The useful next work is now external: fixture inspection/construction and
these measurements. Digital work remains possible, but cannot supply the
missing physical properties. No more N11 frame or E04 power-loss refinement is
needed to define this experiment.

## Evidence and handoff

- [Prospective calculation contract](contact-fixture-contract-2026-10-23.md).
- `simulation/configs/contact-fixture-v1.json`: explicit input geometry.
- `scripts/contact_fixture_design.py`: reproducible statics and figures.
- `work/contact-fixture-v2/summary.json`: 61 nominal, 16 sensitivity, 9
  short-traverse static positions and 6 feet comparisons; source hashes and
  individual force vectors. V1 is retained; V2 changes plot labels only.
- `work/contact-fixture-tests-v1`: 15 selected tests pass, including hand
  solutions, independent 3D reconstruction, impossible strap/contact cases,
  affine mass dependence and earlier contact-audit tests. No physics module changed.
- [Operator record template](contact-fixture-record-template.md): fill with
  actual data; blank entries cannot count as a pass.

Reproduce with the existing environment and a fresh output directory:

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
& .venv-r39-check/Scripts/python.exe -m scripts.contact_fixture_design --output work/contact-fixture-reproduction-v1
```
