# Holding both hands in place leaves up to 20 conflicts

**Pause the hand layout search.** Applying the same rule to every reach left fewer blocked positions than changing only the arms that crossed the wall. A new reach failure appeared in one flagged frame. The path still obstructs some hands. The larger unresolved question is whether the revised model can return weight to the feet.

[Dashboard](http://127.0.0.1:8765/#overview) | [Earlier comparison](nine-levels.md) | [Results](../project/nine-both.json) | [Arm calculation](../scripts/nine_both.js) | [Matched counts](../scripts/nine_both.py)

## What changed

We drew both hands at their quarter-support positions and orientations relative to the wall. At full simulated support the shoulders moved with the torso. Each arm kept its two segment lengths. We picked the nearest geometric elbow solution before looking at earlier failures. This is a sensitivity test. The recordings do not show that both hands were on holds throughout each climb.

Each row uses the same 46,311 positions. The first column of counts carries both hands with the torso at full support. The second revisits only arms that newly crossed the wall. The third applies the new rule to the entire sample. The last two columns compare individual positions against the selective replay.

| Drawing | Move with torso | Selective | Hold both | Cleared | Newly blocked |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 436 | 20 | 8 | 12 | 0 |
| Turn hand only | 86 | 10 | 6 | 4 | 0 |
| Wrist midpoint only | 786 | 31 | 20 | 12 | 1 |
| Both changes | 531 | 31 | 18 | 14 | 1 |

We checked arm length first, then wall clearance and then contact with the supports and lines. A failed position counts once. The report also compares against the original quarter-support stance, which had 9, 6, 19 and 24 failures respectively.

| Drawing | Outside reach | Wall | Upper support | Lower support |
| --- | ---: | ---: | ---: | ---: |
| Original | 0 | 1 | 7 | 0 |
| Turn hand only | 0 | 0 | 6 | 0 |
| Wrist midpoint only | 1 | 6 | 13 | 0 |
| Both changes | 1 | 2 | 0 | 15 |

Both new failures refer to the same right wrist on the middle shape at 120 kg. In frame 4279 of the first climb, the target exceeded geometric reach by 0.0026 mm. The recorded wrist span was already flagged. The hand drawing was over 440 mm from the wall, so requiring that hand to remain stationary is especially questionable. We retained the failure. This tiny model difference gives no useful physical tolerance.

The same limits as the [five-stance comparison](nine-levels.md) apply. Positions repeat frames of one performer across three body shapes and wearer masses of 60, 90 and 120 kg. Both climbs influenced the path choice. The alternate waist estimate stays separate. These static solutions cannot establish continuous movement, anatomical joint limits, grip, fit or human safety.

## Reproduce

Use the [private matched inputs](nine-spans.md) and a fresh output file.

```powershell
$env:PYTHONPATH="tmp/pose-study"
python -B -m scripts.nine_both --folder tmp/spans-repeat --output tmp/both-repeat.json
python -B -m unittest scripts.test_nine_both
```
