# Does one central pull have the same effect as two?

**[Updated geometry results](endpoint-review.md)**. This earlier analysis drew the lines to the fixture centres. The revised estimates use the force model's endpoints.

**A single pull can come close to the same net force and still miss a turning effect.** In the virtual turns with equal line tensions the median peak force mismatch was 0.15%. Even if one force could act anywhere and match the net force exactly, the median peak missing moment was 18.4 N·m per kN. Keep the two pull points in the reference simulation. We have not established how many motors are needed.

[Dashboard](http://127.0.0.1:8765/#overview) · [Results](../project/central-pull.json) · [Reproducible calculation](../scripts/central_pull.py) · [Turn selection](turn-travel.md)

The [sideways simulation](roll-response.md) then tested how far the two tensions diverged in the existing two-drive model. The results are provisional because the disturbed runs failed a numerical check.

## Two choices that look similar

A central pull applies one force at the midpoint. It supplies zero moment about that point. Two lines retain separate application points and can create a moment even with equal tension. Giving both lines equal tension still allows their lengths to change differently. The [travel comparison](turn-travel.md) had tested making the changes equal instead.

We kept the same 16 one-second windows from one climber and the same virtual geometry. Each row assumes a different division of the sum of the two tension magnitudes. None of the turn forces was measured. For each window we took a peak for each quantity, then the median across windows. The peaks may occur at different times.

| Assumed left / right split | Force error, centre to centre | Moment missing at midpoint | Moment missing even with a free point | Moment error if both lines share tension equally |
|---|---:|---:|---:|---:|
| 50 / 50 | 0.15% | 18.89 | 18.41 | 0 by definition |
| 60 / 40 | 2.35% | 76.18 | 17.66 | 70.98 |
| 40 / 60 | 2.50% | 73.74 | 17.66 | 70.98 |
| Split proportional to geometric lengths | 0% | 20.33 | 18.41 | 4.46 |

All moments in the table are normalised by the original net force, in N·m per kN. This expresses the scale of the turning effect without assigning a load to a person. The final row deliberately makes the net force align with the central direction. It still leaves a moment. The final column keeps both points, fixes the sum of tensions and splits it evenly. No actuator, mounting or control performance follows from that arithmetic.

## Why moving the pull cannot always fix it

We sum the two forces to get F and sum their moments about the midpoint to get M. The central comparison chooses the closest nonnegative force along the direction from the eye midpoint to the fixed-anchor midpoint. We report the residual force divided by the magnitude of F.

Separately, grant a single force the exact vector F and any point of application. Its moment r × F is always perpendicular to F. A moment along F cannot be reproduced. The smallest possible moment error divided by the net force magnitude is therefore `abs(M · F) / |F|²`. Using millimetres yields the same numerical value as N·m per kN. The calculation checks the scalar triple product and reconstructs the best free-point moment. A separate least-squares test uses metres and a normalised force.

This comparison asks about exact substitution. A different contact model could change which moments are required. We have no tolerance for deciding whether an error is acceptable or evidence that this motion could occur under load.

## Checks and limits

- In all nine [straight simulations](drive-prices.md) the largest central direction error across 4,755 readings was below 0.00005%. The largest missing midpoint moment was below 0.0013 N·m per kN. We used logged forces and removed one exact duplicate terminal frame from the finer 120 kg record after checking timestamps and tensions. These older runs assumed 66.743 kg of equipment.
- Every reference window had at least one nonzero free-point residual under equal tension. Window peaks ranged from 4.73 to 52.85 N·m per kN. Six disjoint windows gave a median of 22.78. Smoothing the markers gave 18.87. The rotation-only case gave 19.59. Translation alone gave zero free-point residual but could still miss a moment at the midpoint.
- The original windows overlap, cover six stretches and predominantly represent right turns. We checked the archived endpoints and travel statistics across all ten registrations. Only the two moving endpoints were screened against the wall. A full-body test, independent review and cost comparison remain open.

## Reproduce

Use the same verified local clips and simulation traces as the [turn study](turn-travel.md). Choose a fresh output path.

```sh
python -B -m scripts.central_pull --output tmp/new-central.json
python -B -m unittest scripts.test_central_pull scripts.test_turn_travel desk.test_server
```
