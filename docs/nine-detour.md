# Rear supports clear the boxes, but a line nearly touches an arm

**The revised path cleared the equipment and the model balanced through all nine baseline transfers.** On the tall 120 kg model, the right line passed only 0.59 mm from the forearm with elbows raised. The simulation used a centreline with zero thickness. Check line width before treating this as a viable movement layout.

[Dashboard](http://127.0.0.1:8765/#overview) | [Transfer results](../project/nine-detour.json) | [Closest approach](../project/nine-close.json) | [Earlier conflicts](nine-pull.md)

## What changed

Both rear supports now pass below the equipment before rising behind it. We retained the Flat layout, the shifted line origins and the same remote endpoints. The old crossings reproduced at both ends of all nine baseline cases. The side views on the dashboard show one support and three of the nine boxes at the short 60 kg start.

The [mass calculation](../scripts/nine_detour.py) spreads the historical 2.65934 kg structure and mount estimate uniformly over the virtual links. These move with the lower segment. We moved the frame mass from the upper segment to the lower one, recalculated both mass centres and translated the model coordinates to preserve the joint, line origins and contact tips. The new frame centre is about 178 mm above and 42 mm behind the joint in lower coordinates. That leaves 1.03066 kg at an unknown upper position within the separate 30 kg equipment allowance.

| Placement of the remaining mass | Transfers balancing and clearing the samples | Smallest flat-start heel margin |
| --- | ---: | ---: |
| Centred | 9 of 9 | 1.52 mm |
| Rearward | 8 of 9 | -1.30 mm |
| Forward | 9 of 9 | 4.36 mm |

The three shapes are crossed with 60, 90 and 120 kg wearers. We used the previous front and rear planes. On the short 60 kg shape, putting the remaining mass more than 83.6 mm rearward consumes the standing margin. The failed case retained its full-support result only.

The revised links are about 5% longer. If the historical mass scales with length, the estimate rises to 2.79–2.80 kg and leaves 0.89–0.90 kg unplaced. This separate sensitivity check covers standing and full support only. The historical mass includes mounts and does not measure the revised frame.

## What the checks cover

The independent body calculation checked 5,227 static states, including 201 states for each successful transfer. Both residual accelerations stayed below 3e-11 in m/s² and rad/s². We kept the previous floor model, which allows translation. These are separate equilibria.

The [surface screen](../scripts/nine_detour.js) checks body surfaces in four held arm poses, all nine box interiors against the lines and links, and body clearance to the wall and floor. We checked two mesh resolutions and both the fixed model tips and their wall projections. Using the projected endpoints for the frame mass would change its gravity moment by at most 0.021 N·m at the sampled starts and 0.130 N·m at full support. The mass calculation uses the fixed tips.

The [closest approach replay](../scripts/nine_close.py) found the right forearm at the unloaded start on all three meshes. The gaps were 0.763, 0.593 and 0.589 mm. Scanning every triangle of that arm part [reproduced the indexed minimum](../scripts/nine_close.js). The pose is held even at the unloaded start. A slack line could follow a different path. Neither actual motion nor the fit of a full harness has been established.

## Reproduce

Use the existing replay inputs and fresh paths. The second report reads the tracked first report.

```powershell
$env:PYTHONPATH="tmp/pose-study"
python -B -m scripts.nine_detour --output tmp/detour-repeat.json
python -B -m scripts.nine_close --output tmp/close-repeat.json
python -B -m unittest scripts.test_nine_detour
node --test scripts/test_nine_detour.js
```
