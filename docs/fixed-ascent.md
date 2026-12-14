# Straight climbs with a single fixed frame

**All six cases completed the straight ascent and top hold at both time steps.** The same frame and line attachment positions worked in this simulation. The closest case came within 0.78 mm of the peak height limit. The [full-body replay](frame-fit.md) checks this frame against the 13 drawings.

[Dashboard](http://127.0.0.1:8765/#overview) | [Paired results](../project/fixed-ascent.json) | [Simulation](../scripts/fixed_climb.py) | [Independent checks](../scripts/fixed_ascent_report.py)

The [speed comparison](slower-climb.md) repeats this grid with a lower cruise request from the same six starts.

## Peak and final heights are different

The target is a 500 mm rise of the moving system's centre of mass. The solver allows up to 575 mm during motion, then requires a finish within 10 mm of the target. The table uses the finer motion step. The durations include the top hold and exclude the earlier four-second preparation.

| Wearer | Gear | Peak rise | Final rise | Time | Weakest row | Highest line tension |
| --- | --- | --- | --- | --- | --- | --- |
| 60 kg | 25 kg B | 574.18 mm | 492.82 mm | 11.655 s | 26.9% | 426.6 N |
| 60 kg | 30 kg | 571.43 mm | 493.44 mm | 11.530 s | 30.3% | 450.6 N |
| 90 kg | 25 kg B | 561.03 mm | 495.62 mm | 11.060 s | 31.2% | 576.4 N |
| 90 kg | 30 kg | 559.51 mm | 495.93 mm | 10.990 s | 35.5% | 602.1 N |
| 120 kg | 25 kg B | 553.29 mm | 497.13 mm | 10.705 s | 39.1% | 730.4 N |
| 120 kg | 30 kg | 552.36 mm | 497.34 mm | 10.655 s | 46.5% | 756.0 N |

At 60 kg with 25 kg of gear the model was already at 491.0 mm and still moving upward at 124.4 mm/s when the first settling sample appeared. The sampled peak came 1.34 seconds later. The coarser solver peaked a little higher at 574.22 mm. The 0.78 mm gap is to a simulation threshold only. Reverting to the earlier adjusted design would do little for this particular peak. Across the four matched endpoint cases, changing models moved the peak by less than 0.05 mm.

## What stayed fixed

We kept one set of four wall points and one pair of line attachment positions across all virtual bodies. We used the [same two gear distributions](fixed-entry.md) and the original shared drive command rule. The model still sets its initial distance from the wall and the two paid lengths separately for each case. These values come from the initial reactions before motion. There is no adjustment to the frame during a climb.

At each start, the simulation replays the 1 ms preparation and compares the full record with the earlier run. The ascent takes that same state, including velocities and line lengths. We check the body hash and compare each initial row force with the last recorded preparation value to within the recording precision. Both motion steps must start from identical frames.

We kept the cruise request at 0.135 m/s and the deadline at 14 seconds. Each drive still receives the shared mean of the two controller requests when eligible. The test checks command delivery at every axis update. Actual commands depend on the state. Neither drive hardware nor a physical harness has been validated.

## Checks and limitations

- Compare motion steps of 0.5 and 0.25 ms. Both runs must pass the existing numerical and motion checks, agree on the terminal state and fault, differ by at most 2 mm in final rise and by at most 2 N in peak tension. The largest differences were 0.011 mm and 0.245 N.
- Check all four point forces and the 10% row share throughout motion. We counted two calls during initialization, then the accepted state and four solver stages per step, plus the last state. An initial audit counted only one startup call. We corrected the count and repeated the pilot before expanding the grid. Both pilot steps reproduced the original frame and sensor records exactly.
- We independently reconstructed each point from the body pose and velocity in 6,680 saved frames. Total normal force agreed within 1e-6 N, centre of pressure and depth within 1e-8 m. The minimum point force across solver evaluations exceeded 11.39 N. The plot uses 100 ms samples and the final sample. The printed peaks come from the full solver record.
- Earlier [separately calibrated climbs](light-gear.md) are included for 60 and 120 kg. They use different preparation and contact stiffness, so this is a comparison of the two models. No matching earlier 90 kg control was available.
- These are straight, pre-attached virtual climbs with no ground reaction. This test does not cover changing body proportions, arm clearance, a sideways turn, descent, landing, failures or recovery. The equipment weights remain assumptions.

## Reproduce

Use a fresh folder and output path from the repository root with NumPy and the simulation dependencies. The first command runs the lightest case at both time steps. The second requires a passing pilot pair. The final tests use only public summaries.

```sh
python -B -m scripts.fixed_climb --folder tmp/check-fixed-climb
python -B -m scripts.fixed_climb --folder tmp/check-fixed-climb --remaining
python -B -m scripts.fixed_ascent_report --folder tmp/check-fixed-climb --output tmp/check-fixed-ascent.json
python -B -m unittest scripts.test_fixed_ascent scripts.test_fixed_entry desk.test_server
```
