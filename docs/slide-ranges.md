# Two layouts clear the test poses but interfere with climbing

**All 13 body shapes cleared 17 poses and had a static balance solution. All 13 then showed contact with the gear during a replay of recorded movement.** The virtual motor boxes in front had overlaps on every assigned shape. The replay shows hands reaching into these boxes and arms crossing the side boxes. The present layouts fail the motion clearance check.

[See the first collisions](http://127.0.0.1:8765/#carried) | [Earlier rigid layout](shift-study.md) | [Results](../project/slide-ranges.json) | [Reproduce the comparison](../scripts/slide_ranges.py)

## First try separate front and back adjustments

We kept all box sizes, heights and lateral positions from the [30 kg trial](light-balance.md). We allowed the four front boxes to move forward together and the seven rear boxes to move back together. The drawing allows up to 86.5 mm forward and 185.02 mm rearward for these groups. All settings remain fixed across poses.

On ten shapes even the most forward available load centre fell short of the balance requirement for a 60 kg wearer with the heavier gearbox estimate. The other three had static solutions at both estimates for 60, 80 and 120 kg wearers. The front group used the full 86.5 mm. The back group moved as follows.

| Shape | Rear displacement | Sampled frames with overlap |
|---|---:|---:|
| Short | 0.005 mm | 5 of 165 |
| Light | 19.68 mm | 4 of 165 |
| Smaller waist and shorter back | 29.14 mm | 2 of 165 |

The rear offsets are only 0.005 mm beyond the geometric cutoff. These numerical examples have no practical clearance allowance.

## Change the spacing between individual groups

We then chose two sets of fixed offsets from the computed ranges. A was tried first. It covered ten drawings. B covered the three remaining drawings with broad waists or large body dimensions. The extra variation was limited to the motor, gear and limiter pairs. The offsets below describe the virtual boxes relative to their original positions.

| Group | A | B |
|---|---:|---:|
| Motor pair | 118 mm forward | 144 mm forward |
| Controller and other electronics | 85 mm forward | 85 mm forward |
| Gear pair | 23 mm back | 39 mm back |
| Limiter pair | 51 mm back | 67 mm back |
| Brake pair | 15 mm back | 15 mm back |
| Power | 28 mm back | 28 mm back |

The unassigned 0.54 or 0.74 kg moved with the mass centre of the four front boxes. The upper segment still carries 24 kg and the lower carries 6 kg. At each assigned setting, we checked three wearer masses independently of the body drawing and both gearbox estimates. The 78 equilibrium solutions used the same +20 mm wall depth setting and -0.01999 radian angle as the previous comparison. The weakest contact carried at least 10.73% against a 10% criterion. The minimum calculated gap between the wall and boxes was 50.0 mm. These are static results with incomplete mass estimates.

## Check movement separately

At each mesh resolution the 13 assignments had **100 overlaps in 2,145 sampled drawings**, counting each affected drawing once. The counts ranged from 3 to 22 out of 165 per shape. Eight shapes admitted the other layout in the 17 poses. All eight alternatives also showed overlaps on replay. We did not repeat static balance on those alternatives. Both resolutions also found conflicts on the three simpler settings above.

The replay used every 48th frame number among complete frames from two clips of one performer. The poses come from the [existing motion data](rig-replay.md). The two meshes check numerical sensitivity and do not increase the number of independent observations. This is a geometric replay. It cannot establish physical fit, force, stability during movement or whether the missing hardware fits the mass allowance.

## How we checked the ranges

The [depth calculation](../scripts/slide_ranges.js) clips each triangle to the horizontal and vertical footprint of a box, then projects the clipped polygon onto the depth axis. It merges overlapping forbidden intervals and preserves gaps between them. The two meshes and 17 poses constrain the allowed outward shifts. The footprints of the boxes are separated on at least one fixed axis.

We used the original dimensions for choosing examples and reduced each half-dimension by 0.001 mm to make the exclusion test more permissive. For each shape we compared the most favourable remaining centre with the [necessary balance bound](shift-study.md) at the actual height. All candidate drawings were checked again in both torso and world coordinates. Only the sampled settings failed movement. Other placements remain open.

**Paused for the [weight and cost review](system-screen.md).** If we keep this drive, include the moving hands and arms in the depth ranges before choosing a setting. If depth alone cannot work, identify the first conflicting group and test a different height or lateral position. Keep the original 40 kg control. No timed climb or human use.

## Reproduce

Use the [verified clip inputs](rig-replay.md), Python with NumPy, SciPy and ezc3d, and Node. The tests can check the stored comparison without downloading motion data.

```sh
python -B -m scripts.slide_ranges --output tmp/new-slide-ranges.json
python -B -m unittest scripts.test_slide_ranges desk.test_server
```
