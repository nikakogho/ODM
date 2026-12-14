# Does the disturbance direction matter?

**Yes. In the 120 kg reference case the smaller contact carried as little as 8.60% of the wall reaction in one direction and 32.34% in the other.** The model requires at least 10% at every force evaluation. The forward failure remains. The reverse result also changes which of the three assumed distributions has the largest minimum.

Open [Compare balance](http://127.0.0.1:8765/#carried) on the dashboard. Select a simulated person mass. Each row assigns the same [62.143 kg equipment estimate](carried-mass.md) differently between two body segments. The horizontal scale ends at 50% because the less loaded of two contacts cannot carry more than half the total. The marks at 10% show the study criterion.

## Two directions at 120 kg

| Gear fraction on lower segment | Quiet | Forward | Reverse |
|---|---:|---:|---:|
| 40% | 23.18% | 0.40% | 24.01% |
| 45% reference | 31.63% | 8.60% | 32.34% |
| 50% | 38.95% | 15.76% | 30.46% |

The table uses the finer 0.25 ms step and counts the minimum over the entire run. All six quiet repetitions matched the archived input, initialization, settings, frame and trajectory hashes. The [forward comparison](carried-split.md) was reused. Every reverse run matched its forward starting state and its quiet control through the first 76 recorded frames. Each allocation has its own recalculated equilibrium.

### Why the reverse column turns down

We independently reconstructed the two contact forces at saved frame times. For the 40% and 45% reverse cases, the **lower contact** had the smallest sampled share near 1.56 and 1.54 seconds. At 50%, it was the **upper contact** at 6.76 seconds. Both time steps showed the same change. These times refer to saved frames. The table uses all solver evaluations.

Both steps agreed on the 10% decision in all 12 new cases. The largest difference in minimum share was under 0.0006 percentage points. Differences in rise were under 0.011 mm and peak line tension under 0.204 N. The finer reverse runs at 45% and 50% ended 5 ms earlier than their coarse counterparts. The signed impulse check uses each actual duration.

## Light endpoint

**At 60 kg all nine cases cleared the simulation criterion at both time steps.** The reverse disturbance gave the smallest share in each row. At 120 kg the forward disturbance gave the smallest share in each row. A single direction would miss one of these patterns.

| Gear fraction on lower segment | Quiet | Forward | Reverse |
|---|---:|---:|---:|
| 40% | 41.47% | 37.33% | 26.57% |
| 45% reference | 38.35% | 41.20% | 23.60% |
| 50% | 35.51% | 38.04% | 20.89% |

The same 62.143 kg equipment estimate applies at both endpoints. The imposed moment scales with person mass, so its magnitude at 60 kg is half that at 120 kg. Each direction comparison uses the same magnitude within one row.

All 18 light runs completed the simulated ascent. The two available 0.5 ms reference cases at 45% reproduced their archived frame and trajectory hashes. The largest differences between steps were under 0.0043 percentage points in contact share, 0.009 mm in rise and 0.0033 N in peak tension. The nine coarse runs each repeated their terminal frame. The finer runs had 546 paired frames and samples each. A phase label mismatch remained at 1.10 s throughout.

The [110 kg follow-up](carried-middle.md) used the same settings. One forward case fell short. The [earlier 110 kg failure](span-refine.md) used different mass assumptions.

## Limits

The simulations use a virtual turning moment with opposite signs, the same onset and ramp, and a magnitude proportional to person mass. They keep 55% of the person mass on the lower segment. The changing gear distribution is an assumption. The model does not connect the blocks in the full-body viewer to measured masses or motion. None of the three distributions is an established arrangement. These cases cannot establish physical performance, human suitability or coverage of intermediate masses.

The earlier comparison to a different starting configuration remains false. The current comparisons check starts independently at each allocation. Every new 120 kg run retains a phase label disagreement between sensor and frame at 1.10 s. The paired times, positions and velocities agree.

## Reproduction

The [collector](../scripts/carried_reverse.py) writes one private intermediate result per case, including a failure entry if a worker raises an exception. The [report](../scripts/reverse_report.py) checks archived sources, signed exposure, controls, paired recordings and the original numerical tolerances. A missing or incomplete case cannot establish time step agreement.

With both original time step archives for the endpoint in `tmp/span-motion-v1`, run the following with fresh output paths. Each case has a 600-second limit and each batch a 1,800-second limit.

```text
python -B -m scripts.carried_reverse --person 120 --folder tmp/reverse-repeat
python -B -m scripts.reverse_report --person 120 --folder tmp/reverse-repeat --output tmp/reverse-repeat.json
python -B -m scripts.carried_reverse --person 60 --folder tmp/light-repeat
python -B -m scripts.reverse_report --person 60 --folder tmp/light-repeat --output tmp/light-repeat.json
```

Compare the [120 kg](../project/carried-reverse.json) and [60 kg](../project/carried-light.json) reports independently of wall time. Run `python -B -m unittest scripts.test_reverse_report` and `node --test scripts/test_balance_view.js` for offline checks.
