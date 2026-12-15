# Two moments missing from the stopping comparison

**The feet can be close to the floor while the lines still carry nearly the same pull as during descent.** In the uninterrupted 120 kg middle model, the gap under the feet was about 10 mm at 20 seconds. The floor carried no weight. Line pull was 743 N per side, down just 1 N from the end of the fastest sampled interval.

[All 14 records](../project/return-clearance.json) · [Active returns](stance-return.md) · [Separate interruption without a floor](lower-stop.md)

## Where the models differ

The [earlier interruption](descent-loss.md) begins above the floor from a supported starting state, with 6 kg assigned to the lower segment. It does not simulate touching down. The [standing return](continuous-climb.md) includes the feet and the floor. It assigns 7.01 kg of the same 30 kg equipment allowance to the lower segment. Both carry drive and power. The wearer mass is separate.

| 120 kg middle drawing, 0.25 ms step | 16 seconds | 20 seconds |
| --- | ---: | ---: |
| Foot clearance | 257.65 mm | 10.05 mm |
| Mean vertical speed of centre of mass over preceding 100 ms | 116.26 mm/s down | 0.09 mm/s up |
| Line pull per side | 744.37 N | 743.25 N |
| Horizontal wall force | 150.02 N | 138.53 N |
| Floor force | 0 N | 0 N |

The earlier comparison measured how far the **centre of mass** dropped after interrupting the drives. The table shows **foot clearance** with active drives. Subtracting one from the other would mix geometries, speeds, state histories and physical quantities. We cannot tell from the table whether the feet would reach the floor after interruption.

## What was checked

We used the two-reading returns at both 0.50 and 0.25 ms, with the middle drawing at 60, 90 and 120 kg plus the two outer drawings at 60 and 120 kg. These are seven scenarios, each sampled on two time grids. The drawings vary sole position only. The positions in the saved trace appear every 100 ms.

- In all 14 records, the largest average downward speed between consecutive samples after 12 seconds and before first touch occurred from 15.9 to 16.0 seconds. At the end of that interval, clearance ranged from 257.52 to 258.14 mm. The instantaneous speed maximum could fall between samples.
- At 20 seconds, the [return request](../scripts/floor_return.py) reaches the transition between the longer descent and the last approach. The [ascent schedule](../scripts/continuous_climb.py) is traversed in reverse. Clearance ranged from 10.05 to 10.09 mm. The floor carried zero load and the magnitude of average vertical speed over the last sample interval was below 0.1 mm/s in every case.

**Next decision.** Compare these two moments within the same unoccupied floor model, starting with the 120 kg middle case. Require the approach to reproduce the corresponding active return before changing the virtual response. Keep full contact history and numerical failures. The missing outcome is how the simulation transfers load when the floor becomes available during an interruption.

## Reproduce

```sh
python -B -m scripts.return_clearance --output tmp/check-return-clearance.json
python -B -m unittest scripts.test_return_clearance
```
