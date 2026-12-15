# The simulated climb goes past the target before settling

**The virtual body passed 50 cm, then settled slightly below it.** The two support layouts gave nearly identical heights in the cases we checked. The motion result gives us no reason to allocate more of the same equipment mass to the frame. The [arm conflicts](nine-branch.md) still matter.

[Dashboard](http://127.0.0.1:8765/#overview) | [Moving results](../project/nine-rise.json) | [Starting balance](nine-hold.md) | [Simulation](../scripts/nine_rise.py)

## What moved

We compared the tall 60 kg model and the short 120 kg model with 30 kg of equipment each. The two combinations deliberately pair different weights with different proportions. They cannot isolate the effect of weight or predict how a different fit would behave. The table shows the finer run of each pair.

| Model | Upper connection | Peak rise | Settled rise | Elapsed | Lowest point load |
| --- | --- | ---: | ---: | ---: | ---: |
| Tall 60 kg | Original | 55.77 cm | 49.47 cm | 11.63 s | 25.59 N |
| Tall 60 kg | Near wall | 55.77 cm | 49.47 cm | 11.63 s | 26.95 N |
| Short 120 kg | Original | 54.26 cm | 49.80 cm | 10.83 s | 36.74 N |
| Short 120 kg | Near wall | 54.26 cm | 49.80 cm | 10.83 s | 35.28 N |

The upward command, drive model and 14-second deadline are the same as in the earlier [equipment distribution test](../scripts/lower_ascent.py). Each ascent starts from the end of its own four-second hold with the full weight supported by the lines. The two body segments move and the four wall contacts can unload. Ground contact and arm movement are absent. The layout enters through the mass distribution and local geometry. The simulation does not calculate structural deformation.

## Checks

We compared 0.5 ms and 0.25 ms time steps from identical starting states. Each pair had to agree on the outcome, finish within 10 mm of the target, peak no higher than 575 mm, and meet the existing contact, numerical and stopping checks. These are simulation comparison criteria.

All eight runs retained contact. Between time steps, the largest difference in final height was 0.0136 mm and the largest difference in peak line tension was 0.1630 N. The independent reconstruction from 4,504 saved frames matched wall force within 0.000001 N. That check uses the same contact assumptions as the solver.

Next, follow the same virtual body back down without resetting at the top. Separate the supported return from restoring weight to the feet. Both a physical fit check and a credible total mass and cost remain open.

## Reproduce

Use fresh paths with the earlier replay dependencies. The local folder retains the full traces. Only the reviewed summaries and sampled height curves go into the repository.

```powershell
$env:PYTHONPATH="tmp/pose-study"
python -B -m scripts.nine_rise --folder tmp/rise-repeat --output tmp/rise-repeat.json
python -B -m unittest scripts.test_nine_hold scripts.test_nine_rise
```
