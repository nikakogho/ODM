# Can the virtual fixture stand in for a body?

**Keep the ballast box for statics only.** In 5,427 of 5,428 records, at least one measured torso width or depth exceeds the [nominal 300 × 200 mm box](contact-fixture-test-plan-2026-10-23.md). Width alone exceeds it in 5,365 records and depth alone in 5,421. The box was a compact mass surrogate. Using its empty side space as evidence of body clearance would be misleading.

## What the lateral projection shows

For each profile, take the largest recorded width in the specified set and centre that interval at X = 0. Compare it with the [virtual reference coordinates](../simulation/configs/contact-fixture-v1.json), ignoring height and depth. This deliberately puts different landmarks into the same projected space. It overstates overlap for separated planes but can miss unmeasured anatomy, asymmetry and changes of posture.

| Set of measurements | Observed width | Smallest projected gap to X = ±400 mm | Profiles touching or crossing either X coordinate |
| --- | ---: | ---: | ---: |
| Standing chest, waist and hip breadths | 268–473 mm | 163.5 mm | 0 |
| Same torso plus seated upper-arm and forearm breadths | 412–742 mm | 29 mm | 0 |
| Standing fingertip span with arms extended sideways | 1,434–2,121 mm | −660.5 mm | 5,428 |

The first two rows give different answers about available space. The third is a posture counterexample. **Standing arm breadth in the intended pose remains unknown.** Seated measurements are a sensitivity check. The survey's shoulder landmarks and circumferences cannot supply a relaxed standing outer-arm width.

At the eye coordinates (X = ±355 mm), the seated-arm proxy reaches or crosses the reference in 12 records. At the strap coordinates (X = ±200 mm), even torso breadth alone reaches or crosses it in 190. Strap contacts can be intentional. A shared X coordinate does not establish a collision. A positive gap to an ideal centre does not establish clearance around a component.

## How much the unknowns matter

Projected gap on the closer side equals the lateral reference distance minus half the profile width, the absolute lateral offset, the added layer on that side and any inward extent of the side structure. These illustrative bounds apply to geometry only. They do not move either centre of mass or change the static solutions. None of these allowances was measured.

| Seated-arm proxy against roller centres | Worst gap | Nonpositive gaps |
| --- | ---: | ---: |
| Centred, no allowances | 29 mm | 0 |
| 25 mm lateral offset only | 4 mm | 0 |
| 10 mm added layer per side only | 19 mm | 0 |
| Both together | −6 mm | 3 |
| Both plus 20 mm inward extent | −26 mm | 42 |

The upper bounds of the three allowances give the worst result within this illustrative range because each term reduces the gap monotonically. These counts describe sensitivity to assumptions. They cannot estimate a rate of collisions.

## Why the eight layouts tie here

The [equipment-specific layouts](contact-centre.md) shift only in Y. All eight retain 750 mm between rows. Within each profile, the chest landmark sits 228–512 mm above the buttock landmark. No vertical translation puts both rows inside that measured interval. This limits where the torso data can inform the comparison. The rows have no requirement to coincide with those landmarks.

In the 40 kg equipment example the rows sit at Y = −51.8 and +698.2 mm relative to the surrogate centre. Survey heights start at the floor. The survey does not register the torso to that centre. Similarly, chest, waist and buttock depths span 182–353, 159–379 and 180–349 mm respectively, without locating the front or rear surface relative to the fixture's Z origin. Splitting each depth equally around a centre of mass would add an unsupported assumption.

**Next decision for Fit & design.** Compare the same virtual body pose and finite side surfaces in a common 3D frame when those inputs exist. Until then, retain the lateral bounds and leave the layout choice open.

## Evidence and checks

The [Army measurement handbook](https://github.com/jocimarcan/antopometric-database/blob/4ca9fd8286420e3ad6931c8651c71859ada38ac2/ANSURII-TR11-017.pdf) specifies seated arm measurements in §§6.4.12 and 6.4.40 and standing span in §6.4.75. The torso measurements use §§6.4.18–19, 24, 26–27, 51, 87, 89 and 91. Some protocols change arm position or breathing between measurements. Their maxima describe recorded widths, with no guarantee they bound every posture.

The [analysis](../scripts/body_envelope.py) reuses the [pinned ANSUR II files](fit-study.md), selecting measured person mass from 60 through 120 kg inclusive. The two files contribute 1,495 and 3,933 records. This is an unweighted set of observed cases. It cannot establish population coverage. The [aggregate output](../project/body-envelope.json) contains file digests, assumptions and results. No participant records are saved.

From the repository root, the first command reproduces the aggregate output in memory and prints it. The second runs offline checks of mirrored offsets, exact contact, interval edges, vertical shifts and invalid inputs.

```powershell
python -B -m scripts.body_envelope
python -B -m unittest scripts.test_body_envelope
```
