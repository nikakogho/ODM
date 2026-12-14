# What do the recordings tell us about the hands?

The bent-left-elbow group supports a different hand direction in the drawing. The median angle between the left forearm and the hand marker direction was **33.26°** (range 30.06–38.77°). The 66 observations were consecutive frames of one performer in clip 01_04, about half a second. Six fall on the existing replay clock. They give no independent second example or measured thumb position.

## What was measured

The two [pinned recordings](../work/body-lateral-v1/protocol.json) label WRA and WRB as the thumb and pinkie sides of a wrist bar. FIN is labelled only as the left or right hand. Each exact name occurs once. Both files also contain suffixed tracks described as unknown. The [check](../scripts/hand_coverage.py) ignores those tracks and never substitutes coordinates. A wrist bar spans markers on the recording apparatus. Its length is unsuitable as an anatomical width.

The comparison uses elbow → WRA from the [original pose model](../scripts/rig_poses.py) and wrist-bar midpoint → FIN in the same frame. These unsigned angles do not specify which way a thumb points. The choice of forearm endpoint matters. Using elbow → midpoint instead changes the bent group's left median to 39.48° and its right median from 39.41° to 24.60°. All 65 adjacent pairs in this group turned by at most 3.21° on the left and 2.29° on the right in recording coordinates.

## Coverage and anomalies

All six hand markers were finite throughout both files with no negative residual codes. Selection still requires the original 19 markers. Of 8,644 frames, 7,910 qualified. The [replay clock](../scripts/rig_replay.py) selects every twelfth frame starting at index zero separately in each clip, before removing incomplete frames. It retained 662 of 722 scheduled frames. All retained hand vectors and triangles were nondegenerate.

The diagnostic flags a frame if either wrist bar's length differs by **more than 20%** from its own side and clip median over the original complete frames. This is a sensitivity check. All flagged cases remain in the main summaries.

| Clip | Complete frames | Flagged left / right | Scheduled frames | Flagged left / right | Median angle left / right on complete frames |
|---|---:|---:|---:|---:|---:|
| 01_02 | 3,728 | 33 / 81 | 313 | 3 / 7 | 12.76° / 37.42° |
| 01_04 | 4,182 | 0 / 2 | 349 | 0 / 0 | 15.38° / 38.96° |

Overall 116 complete and 10 scheduled frames were flagged. Removing them for a separate comparison leaves 7,794 and 652 respectively. None belonged to the bent group. In 01_02 the left bar reached 60.55 mm against a 152.10 mm median and the right reached 433.37 mm against 148.35 mm.

Finite coordinates alone give little assurance of tracking quality. The right hand direction in 01_02 changed by up to 71.42° in one 120 Hz interval. Restricting the diagnostic to pairs with both spans unflagged on that side still left a maximum of 33.86°. In 01_04 the left FIN marker moved up to 81.97 mm in one interval despite no left span flags. These jumps could reflect tracking or processing artefacts. The files cannot separate those effects from movement. Adjacent-frame statistics use original consecutive indices within each selection, so the decimated schedule has no such pairs.

## Reproduction

The [aggregate output](../project/hand-coverage.json) includes the two clip hashes, marker descriptions, distributions and paired counts. The script verifies the [published bent-group summary](../project/rig-poses.json) before measuring it. With both local recordings and the reader in `tmp/pose-study`, run from the repository root.

```powershell
$env:PYTHONPATH='tmp/pose-study'
.\.venv-contact-dev\Scripts\python.exe -B -m scripts.hand_coverage
.\.venv-contact-dev\Scripts\python.exe -B -m unittest scripts.test_hand_coverage -v
```
