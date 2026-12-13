# Can two compressive points match the recorded pitch moment?

**Yes for the vertical split.** Across 3,697 recorded samples, both points could push with at least 15.11% of the wall force each. This cleared the 10% study margin. It justifies simulating two independent contacts. It cannot show that the contacts would produce those forces on their own.

| Simulated wearer mass | Lowest share | Limiting point | Time |
| ---: | ---: | --- | ---: |
| 60 kg | 43.27% | Upper | 6.76 s |
| 70 kg | 46.27% | Upper | 7.02 s |
| 80 kg | 43.97% | Lower | 2.04 s |
| 90 kg | 37.87% | Lower | 2.10 s |
| 100 kg | 30.07% | Lower | 2.14 s |
| 110 kg | 20.20% | Lower | 2.16 s |
| 120 kg | 15.11% | Lower | 1.14 s |

## What we checked

The [protocol](../work/contact-rows-v1/protocol.json) was committed in `4802da7c`. The [recorded climbs](motion-replay.md) use ideal moving support and the same 66.743 kg equipment allowance. Only the vertical offsets relative to the line eyes and the study margin come from the [static fixture](../simulation/configs/contact-fixture-v1.json). Other geometry, dynamics and previous results do not carry over.

At the first frame place two mathematical markers in the wall plane on the midline. Express their positions in the lower body's local coordinates, then transform them through each recorded pose. With both forces pointing along the wall normal, the upper share required to match the recorded pitch moment equals the height of the resultant above the lower marker divided by the vertical separation of the markers. The lower share is the remainder. The calculation keeps negative answers and rejects crossed markers. It ignores tip compression. The [source](../scripts/contact_inverse.py) checks the reconstructed force and pitch moment against each frame.

**The symmetry assumption is approximate.** The original trajectories have tiny lateral drift. An initial check for equality of both moments to 0.0000001 N·m failed. Two force magnitudes cannot independently match the total normal, pitch and yaw. We report the separate yaw discrepancy instead of treating this as an exact 3D match. The largest lateral mismatch was 0.114 micrometres, equivalent to 0.0000276 N·m of yaw moment. The predeclared compression and row order tests pass. The forward test keeps all three dimensions.

## Reproduction

Run `python -B -m scripts.contact_inverse` for the [per-mass record](../work/contact-rows-v1/inverse.json) and `python -B -m unittest scripts.test_contact_inverse` for signed force, translation, lateral mismatch and full replay checks. All figures describe the saved frames. Between-frame extrema, stability and physical use remain outside this calculation.
