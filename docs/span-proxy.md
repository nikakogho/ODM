# Can the replay reuse the old arm graphics?

**No. Both lines pass through the old arm shapes in all 3,697 saved frames.** This rules out adding the unchanged [Stage 9A arms](stage-09a.md) to the [shared-spacing replay](span-replay.md) as a consistent depiction of the model. Keep the replay schematic.

The arms are provisional graphics fixed to the upper rigid body. The simulation has no contact between them and the lines. This overlap cannot explain a tilt fault or establish that a person's arm would touch anything.

## One example you can check

At the start of the 120 kg replay, take the right line from its recorded eye to its anchor. At 13.03% of the way along that segment, the line crosses the plane through the centre of the right arm perpendicular to its long axis. The point is **79.19 mm from the centre**, inside the graphic's 100 mm radius. The same simple check places both lines inside their corresponding graphics in every saved frame across all seven nominal cases.

This first example prompted the [protocol](../work/span-proxy-v1/protocol.json). The subsequent [audit](../scripts/span_proxy.py) computed the shortest distance between each finite line and its arm's finite central axis, then subtracted the radius. Even the least negative of these distances was −75.25 mm. The closest point can lie away from the centre plane. These distances describe the drawing alone.

## What could be aligned

The [legacy geometry](../simulation/scenarios/stage_09a_harness_geometry_3d.json) defines arm centres in the upper body frame. Both models use right-handed axes, X lateral, Y up and Z towards the wall. Hamilton quaternions ordered [w, x, y, z] rotate local coordinates into world coordinates. Both put the upper origin 0.28 m along local Y from the shared joint. The replay's upper pose reconstructs that joint at each sample. These checks allow an explicit overlay of the same two graphics without scaling.

The older case assumed 120 kg plus 40 kg of equipment. The replay uses seven person masses and a separate 66.743 kg estimate. The lower-body origin relative to the joint differs. Only the upper arm graphics were borrowed. The eye positions, anchors and poses come entirely from the replay. No lower-body shape, harness path or mass allocation transferred.

## Verification

The [results](../work/span-proxy-v1/summary.json) cover 7,394 line and frame pairs. Exporting the verified full-precision records reproduced the committed replay. Replay rounding changed distances by less than 1.14 × 10⁻⁸ m and changed no classifications. Applying the [legacy signed-distance function](../simulation/src/odm_sim/stage09b1_routed_static_harness_3d.py) in world coordinates at each closest point agreed within 10⁻¹⁵ m. The test leaves intervening times and other postures unresolved.

The [offline controls](../scripts/test_span_proxy.py) independently reconstruct every centre-plane intersection from committed data. The second command needs the original local traces in `tmp/span-motion-v1`. Neither command integrates a trajectory.

```powershell
python -B -m unittest scripts.test_span_proxy
python -B -m scripts.span_proxy --output tmp/span-proxy-check.json
```
