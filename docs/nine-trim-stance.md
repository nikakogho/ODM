# Does the smaller region change who can balance?

**109 of 128 drawings pass all three checks across 60–120 kg.** All 89 [earlier passes](nine-region-joint.md) remain, and 20 drawings regain a pass after trimming. The revised storage depth preserves the count found with the previous balance assumptions. The thinnest heel margin among the original 89 falls from 0.270 to 0.245 mm.

[Aggregate comparison](../project/nine-trim-stance.json) · [Calculation](../scripts/nine_trim_stance.py) · [Independent checks](../scripts/test_nine_trim_stance.py)

| Sequential checks on the same drawings | Original | Trimmed |
| --- | ---: | ---: |
| Existing equipment and harness clear across 60 poses | 116 | 116 |
| Also clear of storage in those poses | 93 | 116 |
| Also balanced at the drawing's paired wearer mass | 93 | 116 |
| Also balanced throughout 60–120 kg | 89 | 109 |

Twelve drawings retain geometry conflicts. Another seven fail floor balance at the light end. All 116 geometry-clear drawings pass the static check from 71.1 kg through 120 kg. Their worst margin is −4.261 mm at 60 kg and +0.964 mm at the paired masses. The earlier common threshold of 66.9 kg covered only 93 drawings. Three newly included drawings failed the earlier standing test as well.

Considering floor balance alone, both shapes pass 120 of 128 across the range and all 128 at the paired masses. The smaller region shifts the required floor support rearward for every drawing. Thus no earlier standing failure can be recovered by this shift, and equal standing counts mean the same drawings still pass.

## Matching the revised load

The [trimmed region](nine-region-trim.md) leaves 725 cells per side. The 10 m BUCKET 15 projection requires 338 per side. Use its 0.93 kg empty-pair estimate once, keeping equipment at 28.1615 kg. The [four earlier frozen allocations](nine-region-stance.md) place 0.29491 to 0.32550 kg of the line in storage at 22 seconds. Each drawing retains its original gear plane and stance assumptions. The screen crosses every drawing with every allocation and all nine frame templates.

Under uniform filling the mean depth moves from 137.135 to 138.847 mm behind the hinge. Moving only the enclosure and stored share changes the signed fore-aft moment by their combined mass times this displacement. Divide by total mass to obtain the floor support shift. At a wearer mass of 60 kg, the rear heel margin falls by 0.024 to 0.025 mm. At 120 kg the reduction is about 0.014 mm. The unloaded upper equilibrium and the active share remain unchanged.

## Interpretation

The 128 drawings and 60 poses used to select the trimmed region also supply this assessment. The comparison tests the internal consistency of that choice. It cannot estimate performance on new drawings or predict adjustment when putting the equipment on. Floor balance uses a synthetic sole and zero pull. Realistic filling, installed mass, clearance outside these samples and loaded motion remain open.

## Reproduce

Use the [matched survey batches](nine-region-joint.md) in the local motion environment with a fresh output path. Individual records stay in memory. The output includes only aggregate counts, margins and synthetic load controls.

```powershell
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_trim_stance --ten tmp/transfer-634 --turns tmp/turn-531 --survey tmp/band-survey --cache tmp/region-joint641 --output tmp/trim-stance-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_trim_stance
```
