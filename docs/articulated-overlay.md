# Does posture change the result with the same mannequin?

**Yes. Moving the elbows outward reversed every result.** With the elbows closer to the torso, both recorded lines missed the arm shapes in all 3,697 saved frames. With the elbows wider, each line crossed the upper arm and forearm on its own side in every frame. Neither pose showed a hand intersection.

| Drawing | Line intersections out of 7,394 | Nearest signed distance per line |
| --- | ---: | ---: |
| Elbows closer | 0 | +115.9 to +120.0 mm |
| Elbows wider | 7,394 | −32.3 to −27.0 mm |

Each observation is one finite line in one frame. The distance is the smallest gap to any of the six arm and hand shapes. A negative value means a line enters a shape. The two drawings use the same dimensions and elbow bend. Only the first shoulder rotation changes on each side.

**Keep the replay schematic.** The [earlier width comparison](arm-width.md) changed the drawing's width. Here one mannequin gave opposite answers in two poses. The replay contains no measured shoulders or arms to tell us which drawing to use. It also supplies no 3D body surface, clothing or line thickness. These numbers describe a graphic, with no physical fit or clearance inference.

## How the drawings were aligned

The [protocol](../work/articulated-overlay-v1/protocol.json) was committed in `d2978757` before comparing the poses. The [script](../scripts/articulated_overlay.py) uses numerical parameters from Google DeepMind's [dm_control suite humanoid](https://github.com/google-deepmind/dm_control/blob/21a9dec6f27944d357ac10dd67188de049e6ac70/dm_control/suite/humanoid.xml), published under [Apache 2.0](https://github.com/google-deepmind/dm_control/blob/21a9dec6f27944d357ac10dd67188de049e6ac70/LICENSE). The model and licence digests were checked. The repository stores the independent overlay calculation and its results.

We assumed that the mannequin's common upper abdominal pivot at rest coincides with the replay joint. In upper-body coordinates this joint is 0.28 m below the upper origin. We fixed this alignment and the mannequin dimensions across all seven nominal cases. Each case still uses its own recorded pose. This is an illustrative alignment. No anatomical measurements establish the correspondence.

Native coordinates run forward, left and up. After the joint rotations, we subtract the native abdominal pivot, map each point by `(x, y, z) → (−y, z, x)` and add the replay joint. This reflection of points keeps the right arm on positive replay X. The saved upper-body quaternion then rotates those coordinates into the replay world. The [plot example](../work/articulated-overlay-v1/summary.json) stores the 90 kg start in upper-body coordinates, including each segment, capsule axis and radius.

The shoulder hinges act in [model order](https://mujoco.readthedocs.io/en/stable/XMLreference.html#body-joint). The right shoulder's first angle is 45° for closer and 0° for wider. The second is fixed at −35.264° approximately, putting the wider upper arm in a lateral–vertical plane. Left shoulder signs are reversed. Both elbow angles stay at approximately −35.264°. These are two separate drawings on the same saved motion. We did not simulate a transition or feed arm forces into the climb. The [tilt failures](span-disturbance.md) remain separate.

## Verification

For each segment pair, projecting the endpoints onto the closest-point direction independently bounds the distance. Values within 0.0000001 m of contact count as unresolved. None were that close. The [offline checks](../scripts/test_articulated_overlay.py) also verify the joint rotations, mirrored poses and constant lengths. For every frame they prove separation in the closer pose with a lateral plane and identify points inside the wider pose's rounded ends in world coordinates.

The first command checks committed data offline. The second reproduces the comparison offline with a fresh output path. The last command optionally verifies the pinned source in memory over the network.

```powershell
python -B -m unittest scripts.test_articulated_overlay
python -B -m scripts.articulated_overlay --output tmp/articulated-check.json
python -B -m scripts.articulated_overlay --verify-source
```
