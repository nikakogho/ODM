# Does the lighter empty pair also match the adjusted volume?

**No.** The 0.28 kg pair misses by 78 or 740 mL per side under its two published capacity ratios. The 1.47 kg example clears the volume calculation, but the [pose replay](../project/nine-band-replay.json) found a left-hand crossing on the tall and middle drawings in frame 3817 of clip 01_04. Keep this placement rejected. No loaded return was run.

[Static results](../project/nine-adjust-mass.json) | [Calculation](../scripts/nine_adjust_mass.py) | [Independent checks](../scripts/test_nine_adjust_mass.py) | [Earlier fixed pair](nine-enclosure-mass.md)

## Volume and empty mass must come from the same example

Each side of the [adjusted pair](../project/nine-band-adjust.json) has 750.59 mL of nominal space. We used the earlier 10 m inventory comparison over the covered records. The listed volumes are scaling estimates. They do not establish actual packing or the weight of a fitted enclosure.

| Reference | Empty pair kg | Estimated mL per side | Remaining mL per side |
| --- | ---: | ---: | ---: |
| ACS-0009-1, 5 L label | 0.28 | 828.35 | −77.76 |
| ACS-0009-1, 9 L label | 0.28 | 1,491.03 | −740.44 |
| BUCKET 15 | 0.93 | 828.35 | −77.76 |
| BUCKET 30 | 1.47 | 648.27 | +102.31 |
| CMC #2 | Unknown | 948.24 | −197.66 |

The [two labels for the lighter pair](nine-small-catalogue.md) remain inconsistent. Neither supports combining its lower empty mass with the BUCKET 30 volume ratio. The [earlier cost comparison](nine-split-budget.md) remains separate. No USD price is available for the 0.28 kg pair.

## Static comparison only

We kept the tall 120 kg drawing, the drive and power allowances and the separate 22 second mass snapshots from both 10 m recordings. About 0.3255 kg of stored line moves to the adjusted centre. The remaining 0.4945 kg stays at the earlier mass point. Added mass is incremental across the pair. Each half carries equal mass with uniform spread. Zero is the common control.

| Added kg | Gear kg | Change in lower vertical moment, kg·m | Change in lower forward moment, kg·m | Pitch inertia, kg·m² | Unloaded heel margin, mm |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 | 27.2315 | −0.0154 | −0.0395 | 6.5008 | 23.874 |
| 0.28 | 27.5115 | −0.1109 | −0.0786 | 6.5076 | 23.703 |
| 0.93 | 28.1615 | −0.3326 | −0.1694 | 6.5232 | 23.309 |
| 1.47 | 28.7015 | −0.5169 | −0.2448 | 6.5359 | 22.983 |

Changes are relative to the original unshifted 10 m case. Both source steps agree to the precision shown. All eight static comparisons passed the reverse check at 99.5% line support. All eight outward readings still slid, so none supplied a stationary target in that direction.

The new tall centre is 20.23 mm lower than the fixed pair and has the same forward depth. At each matched added mass, the original forward moments and heel margins reproduced. Height and pitch inertia changed. Even the [50 m control](nine-stock-return.md) passed the static check before stopping in motion. The shifted mass cases establish no moving limit.

Use the contact environment and original static inputs with a fresh path.

```powershell
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_adjust_mass --output tmp/adjust-mass-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_adjust_mass
```
