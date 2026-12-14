# Does the 120 kg result depend on the assumed equipment distribution?

**Yes. The original virtual case still fails.** Under the same forward disturbance the smaller contact's minimum share of total wall reaction ranges from 0.40% to 15.76% across three assumed mass distributions. That range spans the simulation's 10% criterion. It does not establish a physical arrangement or a way to pass the check reliably.

The simulation separates a 120 kg person from 62.143 kg of estimated moving equipment. It assigns 55% of the person to the lower segment throughout. The [original comparison](carried-balance.md) assigns 45% of the equipment there. Two symmetric sensitivity checks move five percentage points of the equipment total, about 3.11 kg, between the two abstract segments. The total stays 182.143 kg. No component is assigned a physical location.

| Equipment fraction on lower segment | Quiet, 0.5 ms | Quiet, 0.25 ms | Disturbed, 0.5 ms | Disturbed, 0.25 ms |
|---|---:|---:|---:|---:|
| 40% | 23.17856% | 23.17805% | 0.40482% | 0.40434% |
| 45% reference | 31.63180% | 31.63145% | 8.60048% | 8.59999% |
| 50% | 38.95447% | 38.95418% | 15.76056% | 15.76018% |

All eight new runs completed the simulated ascent with both contacts loaded. In the disturbed 40% case one contact came close to zero. A completed motion alone would miss this. The 45% row comes from the [verified earlier replay](carried-peak.md).

## What the comparison controls

Each case starts with its own inertia calculation, equilibrium and contact solution. The initial state and contact settings agree within each quiet and disturbed pair. The first 76 frames also agree. The settings differ across allocations. The result therefore includes a changed starting equilibrium. It cannot isolate a change on a fixed rig. The archived comparison to a different start remains false.

The two time steps agree on the threshold decision in every pair. Among the new runs the largest differences were 0.00051 percentage points in minimum contact share, under 0.004 mm of rise and under 0.130 N of peak line tension. The existing rise and peak tolerances are 2 mm and 2 N. All numerical checks passed. Each run retains a discrepancy between the frame and sensor phase labels at 1.10 s.

## Decision

Keep the 45% reference visible. Neither the [mass ledger](carried-mass.md) nor the [3D model](combined.md) establishes the moving mass distribution. Do not choose an allocation from its score. The [reverse comparison](carried-reverse.md) found a different ranking when the direction changed. The earlier [reversal test](span-disturbance.md) used different masses and preparation.

On the [dashboard](http://127.0.0.1:8765/#carried), select **120 kg** in the direction comparison for the finer-step results. These simulation checks do not validate a load-bearing system or human use.

## Reproduction

The [runner](../scripts/carried_split.py) verifies the retained reference, then runs eight fixed cases with the original 600-second per-case limit. The [results](../project/carried-split.json) include input, initial state, trajectory and frame digests, separate mission and contact checks, numerical comparisons and phase discrepancies. All cases returned complete summaries. The reducer expects those fields and can stop before writing a report if an integration aborts.

Run `python -B -m unittest scripts.test_carried_split scripts.test_carried_peak` offline. For new integrations use `python -B -m scripts.carried_split --output tmp/carried-split-repeat.json` with a fresh output path and both 120 kg archives in `tmp/span-motion-v1`. Compare hashes and outcomes independently of elapsed time.
