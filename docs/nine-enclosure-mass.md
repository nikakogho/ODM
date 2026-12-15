# Would including the empty enclosures change the static check?

**The static return check passes at both known empty-pair masses. The placement still fails on volume.** The [updated pair](nine-band-pair.md) has just 1.236 L of combined space, about 60 mL short of even the smallest sampled catalogue estimate for 10 m. No loaded return was run for these boxes.

[Saved cases](../project/nine-enclosure-mass.json) | [Calculation](../scripts/nine_enclosure_mass.py) | [Independent checks](../scripts/test_nine_enclosure_mass.py) | [Prior mass and cost estimates](nine-split-budget.md)

## Same wearer, different mass distribution

The tall 120 kg comparison freezes the stored 10 m inventory fraction at its [original 22 second reading](nine-offset-shift.md). Each time step gives about 0.32550 kg stored and 0.49450 kg deployed. We moved only the stored fraction. The 10 m, 32 m and 50 m references below keep their original mass at the earlier lower centre. All values agree at the precision shown across the 0.25 and 0.50 ms source records.

| Case | Gear kg | Lower centre depth mm | Lower depth moment kg·m | Lower pitch inertia kg·m² | Unloaded heel margin mm | Prior motion |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Original 10 m | 27.2315 | −15.939 | −1.1670 | 6.4930 | 24.142 | Finished |
| New pair, no added mass | 27.2315 | −16.478 | −1.2065 | 6.4996 | 23.874 | Unknown |
| New pair, add 0.930 kg | 28.1615 | −18.023 | −1.3363 | 6.5186 | 23.309 | Unknown |
| New pair, add 1.470 kg | 28.7015 | −18.902 | −1.4117 | 6.5295 | 22.983 | Unknown |
| Original 32 m | 29.0355 | −15.994 | −1.1999 | 6.4935 | 24.518 | Finished |
| Original 50 m | 30.5115 | −16.038 | −1.2269 | 6.4940 | 24.818 | Stopped at 22 s |

Negative depth is behind the hinge. With the larger empty mass the 10 m case is 0.334 kg lighter than the 32 m reference, yet its lower centre is 2.91 mm farther back and its pitch inertia is higher. The moving result cannot be inferred from the equipment total.

Every new case found a flat start. At 99.5% line support the outward comparison slid and failed the stationary reading check. The reverse comparison stuck and supplied an accepted static target. The [50 m control](nine-stock-return.md) also passed this static test before both moving returns stopped. A static pass establishes no moving mass limit.

## Assumptions and cost

The common pair's combined centre is 320.937 mm below and 139.638 mm behind the drawing hinge. We used the [earlier uniform-spread assumption](nine-offset-motion.md) with the new dimensions. Each added pair mass is split equally and distributed uniformly within the same two volumes. This estimates sensitivity to mass. It does not describe an actual shell or imply that a catalogue product fits.

We removed the stored fraction's original first moment, added the combined stored and empty-pair moment, and divided by the revised lower mass. The pitch calculation includes the change of centre and the uniform spread. The upper segment and all hinge-relative landmarks stay fixed. We reproduced the original 10 m static control and checked the earlier rejected 1.90 L pair's predicted heel change before testing the smaller pair.

Zero incremental mass is a comparison common to all three listings. It assumes no net new weight and gives no price credit. The full additions count the [archived pair totals](../project/nine-split-budget.json) once. They leave all other allowances intact.

| Empty-pair reference | Pair mass | Pair USD | Additional USD | Including prior spending USD |
| --- | ---: | ---: | ---: | ---: |
| BUCKET 15 | 0.930 kg | 129.90 | 2,133.95 | 2,550.24 |
| BUCKET 30 | 1.470 kg | 169.90 | 2,173.95 | 2,590.24 |
| CMC #2 | Unknown | 248.00 | 2,252.05 | 2,668.34 |

The third mass remains unresolved. There is no full-addition estimate for it. These subtotals omit unpriced integration work, and the installed mass is unknown. Keep this as a sensitivity until a volume comparison survives the geometry checks.

## Recheck

Use the contact environment, original static inputs and a fresh output path.

```powershell
$env:PYTHONPATH='tmp/pose-study'
$env:OPENBLAS_NUM_THREADS='1'
.venv-contact-dev/Scripts/python.exe -B -m scripts.nine_enclosure_mass --output tmp/enclosure-mass-repeat.json
.venv-contact-dev/Scripts/python.exe -B -m unittest scripts.test_nine_enclosure_mass
```
