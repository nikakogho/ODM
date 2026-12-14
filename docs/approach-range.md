# Did the slower simulated climb work between 60 and 120 kg?

**All 21 conditions passed at both time steps.** The 60 kg model came closest to the height limit, with 8.25 mm to spare. The next uncertainty is where the equipment mass sits on the body. All seven models used the same assumed mass distribution for the gear.

[Interactive results](http://127.0.0.1:8765/#carried) | [Comparison](../project/approach-results.json) | [Intermediate runs](../project/approach-range.json) | [Original overshoot and speed change](approach-study.md)

## What changed with wearer mass?

Each row combines six integrations. We took the highest rise, greatest absolute final error and lowest share of wall force separately across steady, forward and reverse pitch conditions at both time steps. Each contact had to carry at least 10% of the combined wall force. The 50 cm climb had to finish within 10 mm of target and stay below or at 575 mm throughout.

| Wearer | Highest rise | Final error | Lowest share | Direction giving lowest share |
|---|---:|---:|---:|---|
| 60 kg | 566.75 mm | 5.56 mm | 16.76% | Reverse |
| 70 kg | 562.86 mm | 4.75 mm | 16.94% | Reverse |
| 80 kg | 559.60 mm | 4.09 mm | 17.61% | Reverse |
| 90 kg | 556.83 mm | 3.56 mm | 18.50% | Reverse |
| 100 kg | 554.47 mm | 3.10 mm | 19.62% | Reverse |
| 110 kg | 552.39 mm | 2.72 mm | 21.23% | Reverse |
| 120 kg | 550.61 mm | 2.39 mm | 19.25% | Forward |

The more demanding disturbance direction switched at the last sample. Checking reverse disturbances alone would overstate the 120 kg result by more than four percentage points.

## Controls and limitations

We reused 12 slower endpoint runs from the [steady](../project/approach-study.json) and [disturbed](../project/approach-disturbance.json) studies and ran the 30 missing integrations. Each model starts attached. Its initial state is solved separately for its mass. The seven masses use seven different starting settings, each held fixed across directions and time steps. The solver assigns 55% of person mass and 16 kg of equipment to the lower segment, with the remaining 45% and 24 kg above. The cruise request stayed at 0.135 m/s. Each disturbed run matched the first 76 frames of its steady control.

Halving the integration step from 0.5 to 0.25 ms preserved all outcomes. Differences stayed below 0.074 mm in peak height, 0.012 mm in final rise, 0.185 N in peak tension and 0.0031 percentage points in minimum share. Every run finished by 11.32 seconds within the 14 second window. The saved frame and sensor labels still differ at the 1.10 second transition. The 90 kg runs show another difference at 9.52 seconds at both steps. At 100 kg a second difference appears at 5.80 seconds only at the coarser step.

These are seven discrete mass samples with fixed body geometry. Continuous coverage, fit across different shapes, adjustment when putting on the harness and safe human use all remain unverified.

## What would the assumed inertia require?

The [model](../simulation/src/odm_sim/e02_engineering_inputs.py) applies fixed radii of gyration to each combined segment. As a sensitivity check, suppose the person alone has those same radii and centre, as in the [centred control](../scripts/spatial_body.py). Keeping the combined centre then requires the gear centre to coincide with it. Subtracting the person's moments from the combined moments requires the gear to have those same radii in the local axes, assuming rigidly carried mass.

For example, squared radius about X is the sum of the mass-weighted variances along Y and Z. Solving the three equations gives `Vx = (ky^2 + kz^2 - kx^2) / 2`. A mass distribution confined to a span W has variance at most `W^2 / 4` because every point lies within W/2 of the midpoint and variance is minimised about the mean. This gives the following necessary spans of the gear mass.

| Segment | X across | Y vertical | Z depth |
|---|---:|---:|---:|
| Upper | 518.0 mm | 349.2 mm | 349.2 mm |
| Lower | 661.4 mm | 415.8 mm | 408.2 mm |

The [earlier width study](flank.md) considered 420 and 620 mm for upper volumes only. The smaller width falls 98 mm short of the conditional minimum for the upper gear. Extending the larger width to the lower gear as a hypothetical constraint would leave it 41.4 mm short. Width alone does not determine pitch inertia about X.

These spans depend on an unmeasured assumption about the wearer alone. They are neither harness dimensions nor proof that the design fails. The next comparison should compute the centre and inertia from an explicit [partial inventory](traction-support.md) on the short and two near-80 kg profiles. The lighter example with the earlier limiter pair leaves just 0.54 to 0.74 kg of its 24 kg upper allowance. Keep unknown weights and dimensions visible. Check how much the result changes with more compact equipment before reusing the old motion result.

## Reproduce

Use fresh paths under an existing scratch directory. The first command creates a new set of intermediate cases. The second rebuilds the comparison from the committed reports. The offline tests check source identity, all pairings and the span calculation.

```sh
python -B -m scripts.approach_range --folder tmp/repeat-range --output tmp/repeat-range.json
python -B -m scripts.approach_results --output tmp/new-approach-result.json
python -B -m unittest scripts.test_approach_range
```
