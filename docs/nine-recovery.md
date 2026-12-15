# Foot position explains much of the missing support in the simulation

**The wider frame can return nearly all of the initial load to the feet when the model knows their exact position.** It still presses against the wall. All the brief losses of foot contact before the new observation remain.

[Dashboard](http://127.0.0.1:8765/#overview) | [Stationary solutions](../project/nine-balance-return.json) | [Repeat trips](../project/nine-recovery.json) | [Earlier floor comparison](nine-floor.md)

## Could the final stance support the load?

The two-reading estimate in the earlier runs left the feet with about a third of their starting support. We first held the observed foot location fixed and asked which positions balance at the original line tension. The returned models were tilted forward. The previous calculation assumed a rear pivot, so we used the measured front edge to locate the sole and tested both directions of rotation and a flat sole.

The [static comparison](../scripts/nine_balance_return.py) found two solutions for each of eight recorded outcomes within four degrees of flat. One lost all wall pressure. The other kept one of the two wall rows loaded and recovered over 99.9% of initial foot support. At that solution, the old estimate was 0.94 to 1.85 mm short. Both solutions stayed within the friction and joint limits. We checked the dense foot drawings, the line forces and the two moving body segments at rest. Repeating the search at 0.005 instead of 0.01 degrees gave the same roots. This search can miss roots that do not change sign. A balanced pose alone does not establish stability.

## Can the moving model get there?

We ran the floor simulation again, using only information available at 22 seconds. The new calculation observes the sole position at that instant. The stationary solutions above use later positions and serve only as a comparison. We checked which edge carried the load against the reactions recorded in a separate run. We also [repeated the single-reading calculation](../scripts/nine_single_cases.py) with the same one-second ramp, so the comparison separates the estimate from the timing of the previous second correction.

Each pair repeated the same approach with 0.5 and 0.25 ms steps. All 221 saved observations through 22 seconds matched the earlier run at the same step. The table shows the finer runs. Percentages compare final floor force with starting floor force. The last column is the largest absolute difference from that starting force throughout the last second with the new estimate.

| Model | Upper connection | Two readings | One reading | Foot position | Worst error |
| --- | --- | ---: | ---: | ---: | ---: |
| Tall 60 kg | Original | 29.9% | 17.0% | 99.99% | 67.13 N |
| Tall 60 kg | Near wall | 30.2% | 17.3% | 100.00% | 5.52 N |
| Short 120 kg | Original | 32.6% | 19.1% | 100.00% | 8.73 N |
| Short 120 kg | Near wall, earlier lift | 32.9% | 19.3% | 100.00% | 10.02 N |

The short 120 kg near-wall case still uses the earlier lift to avoid the previously recorded loss of clearance. Each virtual wearer carries an assumed 30 kg. Weight and proportions vary together in these two examples. Neither the remaining combinations nor real-world sensing or adjustment has been established.

With exact foot position, support fell as low as 91.6% during the final second. The remaining wall pressure was 21.1 to 28.8 N at the end. The earlier contact gaps and [arm conflicts](nine-branch.md) remain open. Next, vary the assumed foot position to see how much measurement error changes the outcome.

## Reproduce

Use the [floor study](nine-floor.md) to generate the baseline folder first. Choose new paths for the remaining folders and files.

```powershell
$env:PYTHONPATH="tmp/pose-study"
python -B -m scripts.nine_balance_return --baseline tmp/floor-repeat --output tmp/static-repeat.json
python -B -m scripts.nine_stance_cases --folder tmp/observed-repeat
python -B -m scripts.nine_single_cases --folder tmp/single-repeat
python -B -m scripts.nine_recovery --baseline tmp/floor-repeat --single tmp/single-repeat --observed tmp/observed-repeat --output tmp/recovery-repeat.json
python -B -m unittest scripts.test_nine_recovery
```
