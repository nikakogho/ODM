# Can the revised layout carry the simulated equipment?

**No single configuration joins the new layout, the powered replay and a complete price.** Keep the revised layout as an integrated-drive drawing. The [powered replay](nine-power.md) uses the Flipsky model and a 9 Ah electrical supply. The [nine boxes](box-audit.md) contain two integrated drives and the outline of a 5 Ah pack. The [partial total](nine-scope.md) for that comparison is $2,485.34 including $416.29 already paid. It leaves $514.66 to the planning stretch figure for all missing costs. No cost or added mass has been established for the row change.

## Why the new balance result matters

The [row permutation](../project/nine-rows.json) and [inward shift](../project/nine-row-step.json) put the drive row above the brake row and move both upper rows inward by 10 mm. This LBD case cleared equipment crossings on all 64 drawings. The smallest paired zero-pull margin increased from +0.52 to +3.78 mm with the nominal battery and from −2.79 to +0.50 mm with the 2.50 kg power allowance. At an independently imposed 60 kg wearer mass, one and seven drawings respectively still missed the flat start. Moving the rows another 5 mm introduced equipment crossings on 26 drawings.

I held the LBD boxes fixed and applied **net extra mass** equally at the drive centres. The first zero of the smallest paired margin occurred at about **1.267 kg extra** with the nominal pack, but only **0.165 kg** with the allowance. At +0.20 kg the latter minimum was −0.105 mm. This is a sensitivity to location. The [unassigned mass](nine-ledger.md) already counted in the model must not be added again.

| Extra at drive centres, allowance case | Positive on all nine frames | Negative on all nine | No bracket on all nine |
| --- | ---: | ---: | ---: |
| 0 kg | 64 | 0 | 0 |
| 5.16 kg | 12 | 51 | 1 |
| 5.36 kg | 9 | 53 | 2 |

The last two rows use the [earlier reuse mass differences](nine-scope.md) as stress cases. A missing pitch root in the permitted interval gives no heel margin. The separate drive and gear outlines would not occupy these same boxes. Even the gear estimate alone has a 150.5 mm side against a 120 mm longest drive-box side. This comparison cannot predict an alternative layout or rule out reuse elsewhere.

## Next virtual comparison

Compare **original LDB versus stepped LBD on the same retained frame** before another powered replay. Recompute the pose from each layout’s moments and compare the frame-to-box gaps at the tensioned and supported endpoints, preserving any failed entry separately. The [previous clearance calculation](../scripts/nine_depth_frame.py) translated all boxes together. It never interchanged the upper rows. An overlap now could require more space or mass and erase the gain. Passing would settle only that geometry question. The priced drive response and pack charge acceptance would still be open.

## Reproduce the sensitivity

Run in the contact study environment from the repository root. This uses the [paired survey and static frame checks](../scripts/nine_rows.py) in memory. The plane is subtracted inside [Frame.margin](../scripts/nine_depth_stance.py).

```python
from dataclasses import replace
from scipy.optimize import brentq
from scripts import nine_rows as r

sample = r.paired()
frames, _ = r.stance.templates()
boxes = r.geometry("LBD", 10)
y, z = [v / 1000 for v in boxes[5]["centre"][1:]]
for pack in ("nominal", "allowance"):
    base = r.moved(frames[pack], r.shift(boxes, pack))
    def shifted(d):
        return [replace(f, y=f.y+d*y, z=f.z+d*z, gear=f.gear+d,
                        carried_above=f.carried_above+d, box_mass=f.box_mass+d) for f in base]
    def minimum(d):
        return r.stats(r.margins(sample, shifted(d), "paired", 10))["minMm"]
    print(pack, minimum(0), minimum(.2), brentq(minimum, 0, 1.5))
    if pack == "allowance":
        for d in (0, 5.16, 5.36):
            counts = [0, 0, 0]
            for row in sample:
                signs = set()
                for f in shifted(d):
                    try:
                        v = f.margin(row["kg"], row["profile"]["stature"], row["planeMm"])
                        assert v != 0
                        signs.add(0 if v > 0 else 1)
                    except ValueError as exc:
                        if "different signs" not in str(exc):
                            raise
                        signs.add(2)
                assert len(signs) == 1
                counts[signs.pop()] += 1
            print(d, counts)
```
