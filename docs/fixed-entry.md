# Can the frame stay the same across six virtual starts?

**Use the fixed frame and fixed line attachment positions for the next virtual ascent.** All six starts maintained contact throughout the four-second preparation at all three steps. The model still sets the initial distance and line lengths separately. These results give no reason to add moving frame parts for this stage.

[Dashboard](http://127.0.0.1:8765/#overview) | [Results](../project/fixed-entry.json) | [Source](../scripts/fixed_entry.py) | [Input configurations](../project/entry-inputs.json)

## Three layouts, one starting rule

- **Adjusted** uses the [earlier case-specific settings](entry-distance.md). The line attachment positions also vary with wearer mass.
- **Fixed frame** uses the same mean contact positions at every mass. The line attachment positions still vary.
- **Both fixed** keeps the mean frame and uses the same two local line positions for everyone. These are the original midpoint positions at 90 kg.

For every layout we recomputed the initial body distance and line lengths before simulating motion. We retained both body segment orientations, the same two gear distributions and the original checks at 0.25, 0.5 and 1 ms. The six 90 kg simulations do double duty because both fixed layouts coincide there. This gives 30 new runs and 36 comparison records. The two gear choices use identical midpoint line positions.

## What changed

Each cell gives the minimum percentage carried by either row across all three steps and the highest force on one row in the finest run. Forces use accepted states. Each percentage includes intermediate solver stages.

| Wearer | Gear | Adjusted | Fixed frame | Both fixed |
| --- | --- | --- | --- | --- |
| 60 kg | 30 kg | 29.4% / 79.4 N | 30.4% / 80.7 N | 29.1% / 79.7 N |
| 60 kg | 25 kg B | 23.9% / 78.9 N | 25.7% / 80.9 N | 24.5% / 79.9 N |
| 90 kg | 30 kg | 35.9% / 79.7 N | 35.5% / 78.9 N | 35.5% / 78.9 N |
| 90 kg | 25 kg B | 30.4% / 78.6 N | 30.9% / 79.4 N | 30.9% / 79.4 N |
| 120 kg | 30 kg | 40.3% / 90.4 N | 40.0% / 88.1 N | 40.1% / 88.3 N |
| 120 kg | 25 kg B | 38.6% / 88.7 N | 38.0% / 88.5 N | 39.2% / 87.0 N |

With both positions fixed the weakest row stayed above 24.4%, against the comparison rule of 10%. The lowest individual force was 9.67 N. The peak force on a row varied by less than 0.001 N across steps within each case. The initial body position moved 10.62 to 13.60 mm toward the wall relative to the original reconstruction, compared with 3.91 to 18.85 mm for the adjustable layout. These are model outputs. No mechanical tolerance or cost saving has been established.

## What still needs adjustment

The simulation begins with the two lines attached and under tension. Moving the body relative to the wall changes the initial forces even with a fixed frame. This is why a fixed frame can behave differently from the [fixed setting with unchanged line lengths](shared-depth.md). The comparison does not establish how to get into the starting pose or how to fit the torso and legs. The motion model changes mass while keeping segment proportions constant. It does not cover the full-body drawings, intermediate shapes, an ascent or a landing with this frame.

The [straight climb comparison](fixed-ascent.md) continued directly from these holds with both positions fixed. All six virtual cases reached the top hold at both motion steps.

## Reproduce one case

From the repository root, use Python with NumPy and the simulation dependencies. The [replay script](../scripts/replay_entry.py) reconstructs the four endpoint inputs in a temporary directory, checks them against the earlier hashes and compares every result field to the public record. It needs no prior climb traces. Choose `original`, `distance`, `frame` or `both`. The two gear modes are `reference` for 30 kg and `allocated` for 25 kg B.

```sh
python -B -m scripts.replay_entry --variant both --mode allocated --kg 60 --dt 0.001
python -B -m unittest scripts.test_fixed_entry scripts.test_entry_distance scripts.test_contact_entry desk.test_server
```

For a complete repeat using existing trajectories, use [the earlier inputs](entry-distance.md#reproduce) and a fresh output path.

```sh
python -B -m scripts.fixed_entry --reference tmp/check-wide --allocated tmp/check-allocated --output tmp/check-fixed-entry.json
```
