# Does a setting by wearer mass help?

**At 120 kg it lowered the initial landing impulse on both drawings. At 60 kg it raised it on both.** All eight virtual trips finished. Choosing by mass is worth retaining for comparison, but two people of the same mass can have different dimensions. This result cannot establish fit, control quality on a real rig or safety.

[Dashboard](http://127.0.0.1:8765/#overview) · [Mass-based runs](../project/mass-trip.json) · [One shared setting](shared-pickup.md) · [Individual settings](stance-return.md)

## What changed

Only the amount of line requested during the first transfer changed, including its reversal later in the trip. The shared case borrowed 2.349 mm from the 90 kg middle drawing. Here each mass uses the [middle drawing at that mass](../project/climb-range.json), about 1.814 mm for 60 kg and 2.774 mm for 120 kg. Individual settings use each drawing's own calculated endpoint.

Each approach begins in a separately calculated balanced stance with both lines taut. The model assumes 30 kg of equipment beyond wearer mass. Only the sole geometry varies between drawings at each mass. All three approaches use the same two ideal readings during the return. For the shorter 120 kg case, the first reading now occurs about 0.21 s before touchdown. Both readings follow touchdown in the other three cases.

## First contact and final support

Floor impulse sums the force on the feet over the first 50 ms from touchdown. It includes weight transfer. The last column measures the largest difference from initial foot load across all 4,001 points in the final second of the mass-based return. Values below use the 0.25 ms step.

| Wearer | Drawing | Shared N·s | By mass N·s | Individual N·s | By mass, final pause error |
| --- | --- | ---: | ---: | ---: | ---: |
| 60 kg | Shorter | 2.02 | 2.24 | 2.35 | 0.71 N |
| 60 kg | Taller | 2.00 | 2.47 | 2.42 | 1.49 N |
| 120 kg | Shorter | 5.31 | 1.45 | 1.74 | 1.37 N |
| 120 kg | Taller | 7.05 | 3.24 | 1.72 | 2.06 N |

At 0.50 ms the mass-based impulses in the same order were 2.24, 2.47, 1.44 and 3.22 N·s. Both grids gave the same ordering against the two alternatives. Compared with individual settings, the mass setting lowered impulse for shorter drawings and raised it for taller ones. Peak force was sensitive to time step, so it cannot establish a real impact load.

All eight mass-based runs had brief or zero loss of floor contact during the first 50 ms, at most 1.75 ms in total. None lost contact later. This differs from the roughly 55–57 ms of later separation in the individual 120 kg returns. At 24 s the feet carried over 99.8% of their original load and the wall still carried 76–124 N. Full support and return to the initial stance are separate questions.

**Decision.** Pause further tuning. The model has now separated shared, mass-based and drawing-specific requests. The next design constraint is [what the same inventory can afford for fit and stopping](fit-budget.md). No physical load, attachment, protection or recovery capability is established here.

## Reproduce

Use the [existing environment](posture-path.md). The script checks its inputs and recalculates each ascent before replaying it as part of a full trip. Use fresh output paths.

```sh
python -B -m scripts.mass_trip --output tmp/check-mass-trip.json --cache tmp/mass-trip-cases
python -B -m unittest scripts.test_mass_trip
```
