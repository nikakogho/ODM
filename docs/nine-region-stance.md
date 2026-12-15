# Can the same drawings still balance with the new storage mass?

**89 of 128 drawings clear the three available checks across 60–120 kg.** The earlier equipment and harness check and the storage check agree on 93 drawings. Four of those lose floor balance at the light end. All four recover by 66.9 kg in the static model. The earlier geometry used 51 poses and storage used only ten selected poses. This overlap cannot establish clearance over a common motion sequence.

[Standing calculation](../scripts/nine_region_stance.py) · [Aggregate results](../project/nine-region-stance.json) · [Independent checks](../scripts/test_nine_region_stance.py)

## Keep the same drawing throughout

Each row includes only drawings meeting the named condition. The final column assigns every drawing every mass from 60 to 120 kg and gives the lowest 0.1 kg threshold above which all drawings in that row pass through 120 kg. The paired column uses each drawing's own survey mass.

| Group | Drawings | Paired mass passes | Full range passes | Common threshold |
| --- | ---: | ---: | ---: | ---: |
| Standing only | 128 | 128 | 120 | 71.1 kg |
| Earlier right-hip geometry | 116 | 116 | 109 | 71.1 kg |
| Storage check | 102 | 102 | 98 | 66.9 kg |
| Both geometry checks | 93 | 93 | 89 | 66.9 kg |
| Both geometry checks plus both earlier standing estimates | 88 | 88 | 88 | 60.0 kg |

The [earlier comparison](nine-turn-joint.md) retained 108 drawings after geometry and two standing estimates. Of those, 88 also cleared [storage](nine-region-interior.md). All 88 retain balance here. The smallest heel margin among them is just 0.884 mm on a synthetic sole. One additional drawing passes when using the current mass ledger alone.

## Why less equipment can still cost balance

The [28.1615 kg projection](nine-region-mass.md) replaces 50 m with 10 m of virtual inventory and adds the 0.93 kg empty-pair estimate. Removing 3.28 kg from the original lower position leaves the upper model unchanged. The remaining deployed share stays at the original position. The stored share and the empty pair move farther behind the hinge to the region's mean depth. This costs seven standing passes against the earlier nominal 30.5115 kg estimate on the same drawings, from 127 to 120.

We crossed all nine [standing templates](nine-depth-stance.md) with each drawing's stature and original +10 mm placement. The [floor-only test](nine-donning.md) assumes flat feet and zero pull. Each of the four reference heel margins reproduced within 0.000001 mm. Frozen contents at 22 seconds ranged from 0.29491 to 0.32550 kg across the two short and two tall records. The standing moment at fixed wearer mass varies linearly with stored mass, so the endpoints bracket this comparison. The worst floor margin at 60 kg varies from −4.195 to −4.236 mm. The frozen estimates do not bound the moving contents of other drawings.

Retain the four balance failures when comparing changes to the storage shape. The checks give no evidence of real adjustment, installed enclosure mass, packing, loaded return or physical suitability. The counts describe the sampled drawings only.

## Reproduce with private inputs

Use the local batches from the [storage transfer](nine-region-transfer.md) and [turn comparison](nine-turn-pair.md). The calculation repeats the containment checks, verifies the earlier per-cohort controls and combines drawing masks in memory. Only aggregates and synthetic reference checks are exported.

```powershell
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_region_stance --folder tmp/transfer-634 --turns tmp/turn-531 --output tmp/region-stance-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_region_stance
```
