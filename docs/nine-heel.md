# Moving the heel did not change the failed return

For the short 60 kg model with 30.51 kg of equipment, **every drawing landed on the front of the foot and lost contact three times** before the 22-second reading. The brief losses added up to roughly 0.41 seconds. The feet were sliding when the model tried to estimate position. It could not finish the return.

[Motion results](../project/nine-heel.json) | [Drawing assumptions](nine-foot.md) | [Equipment comparison](nine-weighted.md)

## Separate entry from motion

We moved the rear edge of each synthetic sole forward or backward by 2.344 mm, using the difference between two existing drawings. The displacement tapered to zero at the joint depth. Both detailed foot surfaces and their reduced support edges changed together. The toe stayed fixed. The shift represents variation between drawings. We do not know the accuracy of the virtual shoe.

| Heel | Standing margin at zero pull | Margin with initial tension |
| --- | ---: | ---: |
| Back | +4.59 mm | +16.18 mm |
| Original | +2.25 mm | +13.84 mm |
| Forward | -0.09 mm | +11.49 mm |

The forward version could not start flat without tension. To isolate motion we supplied the same tensioned pose and line lengths to all three. The initial floor reaction, contact position and body angles agreed. This leaves entry into that pose untested.

## From the first touch to the failed reading

The unchanged case reproduced the previous moving result on each grid. The feet left the floor at 1.1405 seconds and first touched again at 21.3945 seconds in all six runs. At each time step, the three heel positions gave the same intervals without contact and the same floor load at the reading. These are simulated contact states, with no measurement of a real gap.

| Step | Interruptions before 22 s | Total without support after touching down | Load at 22 s |
| ---: | ---: | ---: | ---: |
| 0.50 ms | 3 | 408.0 ms | 0.1965 N |
| 0.25 ms | 3 | 410.5 ms | 0.1969 N |

The interval total starts at the first return contact and includes the first 50 ms. Stop varying the heel for this failure. Test [what happens at the reading](nine-dwell.md) while keeping the unchanged foot drawing.

## Reproduce

Use new paths and the existing simulation dependencies.

```shell
python -B -m scripts.nine_heel_cases --folder tmp/heel-repeat
python -B -m scripts.nine_heel --folder tmp/heel-repeat --output tmp/heel-repeat.json
python -B -m unittest scripts.test_nine_heel
```
