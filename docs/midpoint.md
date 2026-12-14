# The prediction held at 90 kg, and so did the fixed frame

The previous comparison [froze two predictions](shared-depth.md#next-prediction) before these tests. Both passed all three displacements at both time steps. The unadjusted mean frame passed the same tests. **The midpoint alone gives no reason to prefer an adjustable frame.** The original fixed setting still missed four cases at the ends of the mass range.

[Dashboard](http://127.0.0.1:8765/#overview) | [Results](../project/midpoint.json) | [Source](../scripts/midpoint.py)

## Minimum share of wall force on the weaker row

| Gear | Frame setting | 2 mm away | Start | 2 mm closer |
| --- | --- | --- | --- | --- |
| 30 kg | Predicted | 35.5% | 32.6% | 29.4% |
| 30 kg | Fixed | 33.3% | 35.3% | 32.5% |
| 25 kg B | Predicted | 29.7% | 27.7% | 24.1% |
| 25 kg B | Fixed | 27.9% | 24.3% | 20.6% |

The prediction improved the lowest share for 25 kg B and reduced it for 30 kg. Every point stayed loaded and every four-second hold cleared the 10% minimum. The table uses the lower result across 1 and 0.5 ms steps. Paired results differed by less than 0.001 percentage points.

## What was independent

We fixed the row geometry and used the midpoint of the earlier 60 and 120 kg offsets for each gear load. This gives +2.30489 mm for 30 kg and -2.30489 mm for 25 kg B, relative to the common mean. The fixed comparison uses zero offset. We used no 90 kg contact measurements to choose these values.

The body has 90 kg of wearer mass and unchanged segment proportions. The two endpoint inputs also differ slightly in local line attachment positions. Both variants use the same interpolated positions. The script checks that all other input fields agree apart from name and mass. The test leaves open whether a single set of line positions works across wearer masses.

We rebuilt each start with the original active wall model and verified matching input, preparation and body hashes and paid lengths across variants. The [direct preparation comparison](contact-entry.md) removes that initial support. These tests leave body shape, physical fit and ascent with this geometry unresolved.

## Reproduce

Use the [earlier inputs](shared-depth.md#reproduce) and a fresh output path. Tests use public summaries only.

```sh
python -B -m scripts.midpoint --reference tmp/check-wide --allocated tmp/check-allocated --output tmp/check-midpoint.json
python -B -m unittest scripts.test_midpoint scripts.test_shared_depth
```
