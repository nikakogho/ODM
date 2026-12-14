# How much do drawn arm widths change the shoulder result?

**Only 26 of the 71 original shoulder-strip crossings persisted at all three arm widths.** Those 26 were the same two poses on all 13 builds, left elbow bent and both arms forward. Keep those poses as checks. The apparent left-side bias reverses with wider arms, so the drawing gives weak evidence for prioritising one shoulder over the other.

## Same drawings, three arm widths

Across [13 builds](rig-profiles.md) and [16 pooled poses](rig-poses.md), each entry counts drawings with a surface crossing in the named region. One drawing may affect several rows. The last column counts original crossings that disappeared at one or both alternative widths.

| Region | 85% | Original | 115% | Original cases sensitive |
| --- | ---: | ---: | ---: | ---: |
| Either shoulder strip | 26 | 71 | 112 | 45 |
| Left shoulder strip | 26 | 71 | 82 | 45 |
| Right shoulder strip | 4 | 22 | 85 | 18 |
| Both shoulder strips | 4 | 22 | 55 | 18 |
| Chest | 0 | 7 | 24 | 7 |
| Waist | 0 | 1 | 2 | 1 |
| Right thigh | 3 | 3 | 3 | 0 |
| Left thigh | 0 | 0 | 0 | 0 |
| Any primary band | 29 | 74 | 126 | 45 |

Narrowing the arms removed 45 original shoulder cases and added none. Widening kept every original case and added 41. All 22 original right-side cases also involved the left strip. Of the 71 original left-strip cases, 58 involved the upper arm, 10 the forearm, 13 the hand and 13 the thumb. These counts overlap. Hands and thumbs stayed fixed, so persistence alone cannot establish that the arm model is correct.

**Standing is a separate check.** No shoulder strip crossed the body in any of the 13 standing drawings at any width. With larger arms the chest band crossed the body in 12 standing drawings, compared with zero at the other widths.

## Limits and checks

The [script](../scripts/rig_arms.js) generates each [shaped-band drawing](../desk/rig-bands.js) once, then scales both transverse radii of both upper arms and forearms together about each segment's own axis. Longitudinal coordinates, joint centres, hands, thumbs and all band surfaces stay fixed. The 15% perturbation is a sensitivity choice. There is no measured uncertainty interval or population estimate. Persistence means present at the three sampled widths only.

The [audit](../scripts/rig_audit.js) compares primary bands with body surfaces. It excludes decorative insets, containment, mere touching, movement between poses and interactions between bands. This test cannot establish real interference or fit. Original counts reproduce the [earlier band comparison](../project/rig-bands.json). The [aggregate results](../project/rig-arms.json) separate each strip and body part.

```powershell
node scripts/rig_arms.js
node --test scripts/test_rig_arms.js scripts/test_rig_audit.js
```
