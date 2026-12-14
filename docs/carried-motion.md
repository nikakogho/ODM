# What the harness chapter changes

The wearer carries the motors and power supply. The [reference video](https://www.youtube.com/watch?v=8ouS7G6k04A) gave us two useful questions for the virtual harness. What happens when the waist moves relative to the body? What changes when the wearer bends the legs?

## Observations and limits

- [5:41](https://www.youtube.com/watch?v=8ouS7G6k04A&t=341s) contrasts an earlier front position with equipment at the rear waist.
- [6:51](https://www.youtube.com/watch?v=8ouS7G6k04A&t=411s) describes the harness riding up and the wearer rotating forward. The video does not separate the two effects quantitatively.
- [7:36–8:32](https://www.youtube.com/watch?v=8ouS7G6k04A&t=456s) is the harness chapter. The creator explains how bending the legs changed the first idea, then reports improved comfort. Around [8:02](https://www.youtube.com/watch?v=8ouS7G6k04A&t=482s) the knees are bent while reclined. Around [8:17](https://www.youtube.com/watch?v=8ouS7G6k04A&t=497s) the waist, both upper thigh bands and rear or side equipment are visible in a more upright posture.
- Clothing obscures the upper torso. The footage cannot establish which upper sections carry load, how tightly the waist follows the pelvis, or the equipment mass. The comfort comments describe one demonstration. We kept the full torso in our study.

## Separate the movements

The [comparison](../scripts/carried_motion.js) uses the closer shoulder layout. Every drawing starts from the same build-specific neutral reference. The waist is translated upward relative to the pelvis. The ends at the chest and thighs stay in place. The displacement fades linearly along each connecting panel. The blocks following the pelvis move up with the waist. The torso-following blocks stay with the torso. No material, friction or force calculation sets these shifts. These fractions of the drawn band height are illustrative and were not measured from the video.

The first five pose controls below borrow selected directions from the right-knee-raised pose. Arms keep their neutral directions until the final row. The torso control borrows the entire trunk orientation, including its rotation. The count includes the main bands, shoulder strips, connecting panels and opposing thigh bands. Each drawing counts once. Equipment is checked separately.

| Drawings with a crossing or fold | Unshifted | Quarter band up | Half band up |
| --- | ---: | ---: | ---: |
| Standing | 4 / 13 | 4 / 13 | 4 / 13 |
| Right lower leg only | 4 / 13 | 4 / 13 | 4 / 13 |
| Both legs | 3 / 13 | 3 / 13 | 3 / 13 |
| Torso only | 4 / 13 | 13 / 13 | 13 / 13 |
| Legs and torso | 3 / 13 | 13 / 13 | 13 / 13 |
| Complete right step | 3 / 13 | 13 / 13 | 13 / 13 |
| All 16 grouped poses | 18 / 208 | 135 / 208 | 171 / 208 |

**The shift became most visible when the torso turned with respect to the pelvis.** At a quarter band of imposed rise the waist intersected the body in all 13 complete steps and no standing case. In the unshifted complete step, the three crossings involved the right thigh band. The lower-leg-only control leaves the thigh geometry unchanged. Its unchanged result says little about real knee flexion under load.

## Direction changes the result

The table above moves the waist up the pelvis axis. Repeating the **same distance along the tilted torso** gives 19 instead of 135 flagged drawings at a quarter band, and 106 instead of 171 at half a band. Both controls have 18 at zero. At a quarter band the waist itself crosses the body in two cases along the torso axis versus 123 along the pelvis axis. That difference is much larger than the original count. The dashboard lets you switch between these assumptions.

The rise is imposed on already drawn surfaces. Allowing the band to stretch or change outline would change the intersections. The model cannot determine how much the waist moves or in which direction. A useful observation would track both the torso and pelvis against the same band through a movement. No claim about actual injury, support or comfort follows from these numbers.

Reproduce with `node scripts/carried_motion.js`. The [summary](../project/carried-motion.json) retains paired new and lost conflicts. See also the independent [equipment space comparison](carried-space.md), [mass accounting](carried-mass.md) and [balance study](carried-balance.md).
