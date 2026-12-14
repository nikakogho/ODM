# Can the model balance while its feet unload?

**Changing posture removes the fixed-angle obstacle in the sampled static model.** Holding the feet in place then relies on knowing the final position in advance. The [next comparison](slip-path.md) lets floor friction determine when the feet move. We still have no simulation of the complete transition.

[Dashboard](http://127.0.0.1:8765/#overview) · [Earlier fixed angles](start-floor.md) · [Free feet](../project/posture-path.json) · [Fixed contact](../project/fixed-foot.json) · [Sensitivity](../project/foot-offset.json)

## Two ways to balance the same drawings

Each line in the table covers the shorter, middle and taller drawings. Each mass case includes an additional 30 kg of simulated gear. Body proportions change the feet and the height of the model. They do not change its mass distribution. The frame, wall and overhead points stay fixed.

| Wearer | Free sole movement | First line share meeting the wall split | Initial wall load with fitted foot position |
| --- | ---: | ---: | ---: |
| 60 kg | 9.6–9.7 mm | 42.0–44.6% | 75–79 N |
| 90 kg | 11.8 mm | 31.5–33.4% | 99–104 N |
| 120 kg | 10.8–11.2 mm | 25.2–26.7% | 112–124 N |

**Free feet.** The floor supplies only an upward force. We track the same front and rear sole vertices, separately from the centre of pressure. Their range of movement along the floor is shown above. The starting pose barely touches the wall. Both rows must carry at least 10% each of the total wall load to meet the earlier hold check. The initial part of this comparison does not meet it.

**Fixed contact.** We work backwards from the last free-foot pose. We fix the horizontal position of the edge still touching at that pose and allow horizontal reaction at the floor. In all nine cases both rows now meet the earlier split throughout. This requires an initial wall load while the lines still carry no weight. The calculation omits how that state was reached. At 60 and 90 kg only the rear edge of each rigid foot touches. At 120 kg the sole starts flat and pivots onto its front edge. Pressure on a single mesh edge is an idealization.

## Why this is not a solution for standing entry

Moving the chosen position forward or back by 1 mm changes the endpoint in all 18 comparisons. With the floor carrying zero vertical load, the offset calculations still require 1.40–2.00 N of horizontal reaction in magnitude. Ordinary friction proportional to the normal force cannot supply that reaction at lift-off. The shorter 120 kg example even changes its final contact edge in one direction. The offsets test the assumptions in this model. They establish no physical positioning tolerance.

The fitted case has a horizontal to vertical force ratio below 0.10 at the sampled points before unloading. We checked increasingly small remaining floor shares through 0.001%. The ratio is undefined at zero vertical force. No friction coefficient has been measured. Rotation, foot slip, compliance or a different starting position could all change the outcome.

## What was checked

- At each prescribed fraction of vertical support from the lines we balanced the upper segment's gravity moment about the joint against the existing rotational spring. We solved the lower pitch separately, checking the flat sole first and then the appropriate pivot edge. Ground height follows from the lowest point. The free case solves for displacement towards the wall. The fixed case solves for horizontal floor force.
- We reproduced the earlier seven fixed-angle checks in each example. We then reconstructed the two segments in three dimensions for 201 load fractions, including both endpoints, in each of the nine examples and both contact cases. We checked the foot meshes, applied the four-point wall and line directions, and evaluated the existing constrained body equations. Residual linear and angular accelerations were below 0.000001 m/s² and rad/s² respectively.
- Refining the static calculation to 1,001 fractions reduced the largest adjacent angular change in every case. No sampled gap appeared. Discrete checks cannot prove continuity or stability. The archived sample fields `comYmm` and `comZmm` refer to the lower segment centre. The ideal exact-contact solutions also fall inside the earlier 1 mm contact band. We did not assume an extra material response.
- Support shares prescribe forces directly. There is no control sequence, drive response, impact or transfer time here. A balanced drawing cannot establish physical fit, a safe load, landing or recovery.

## Reproduce

Use the [earlier dependencies](start-floor.md) plus SciPy. Use fresh output paths. Each stage checks the archived sources before proceeding.

```sh
python -B -m scripts.posture_path --output tmp/check-free-poses.json
python -B -m scripts.fixed_foot --output tmp/check-fixed-poses.json
python -B -m scripts.foot_offset --output tmp/check-foot-offset.json
python -B -m unittest scripts.test_posture_path
```
