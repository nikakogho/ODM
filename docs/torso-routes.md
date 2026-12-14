# Where does the line cross the hand?

**The line behind the shoulder crossed an arm or hand with elbows raised on all 13 drawings.** In the middle drawing the line passes through the right hand and thumb. The marker replay rarely flagged this path. Keep it as a comparison and check complete hands during individual reaches before spending another simulation on balance.

[See the two views](http://127.0.0.1:8765/#overview) | [All 14 paths](../project/torso-routes.json) | [Waist comparison](line-clearance.md)

## Why the results differ

The pose labelled *Elbows high* combines 304 frames from the second recording. All 304 were in intervals with continuous waist markers. The wall and marker checks left **77 frames at the 60 kg start and 84 at 120 kg**, each spread over only two intervals. The smallest recorded arm or hand segment gaps for the rear shoulder route were 56.28 and 48.13 mm. At the 50 mm comparison distance, zero and three frames were flagged. At 75 mm both starts had flags in two intervals across the replay.

The drawings give hands volume and extend them along the forearms. The replay tests only a segment from the wrist midpoint to one hand marker, with no separate thumb. A pooled pose can also differ from any actual frame. The [follow-up](reach-paths.md) uses [recorded hand directions](hand-replay.md) and drawn hands on the same frames, separating wall exclusions. We have no measurements of thumb motion.

## What we compared

Each entry is a pair of paths. A link runs from a moving band point to the [higher point](line-clearance.md), then a line runs to the fixed upper endpoint. Direct paths go straight from the band or shoulder strip to the same upper endpoint. They change where forces would act. The higher point still moves with the waist in the linked comparison. These are virtual geometry checks only.

| Start on the drawing | Path | Drawings flagged, 60 / 120 kg | Replay frames flagged, 60 / 120 kg |
|---|---|---:|---:|
| Original waist point | Link | 3 / 3 | 184 / 198 |
| Chest front | Link | 21 / 25 | 737 / 778 |
| Chest front | Direct | 13 / 15 | 520 / 555 |
| Chest front diagonal | Link | 18 / 21 | 613 / 646 |
| Chest front diagonal | Direct | 33 / 40 | 1,142 / 1,191 |
| Chest side | Link | 40 / 41 | 1,089 / 1,139 |
| Chest side | Direct | 82 / 92 | 1,603 / 1,667 |
| Chest rear diagonal | Link | 40 / 41 | 1,107 / 1,158 |
| Chest rear diagonal | Direct | 37 / 38 | 316 / 350 |
| Chest rear | Link | 40 / 41 | 1,066 / 1,119 |
| Chest rear | Direct | 23 / 24 | 76 / 77 |
| Shoulder strip, rear | Direct | 13 / 13 | 0 / 3 |
| Shoulder strip, slope | Direct | 13 / 13 | 18 / 25 |
| Shoulder strip, top | Direct | 10 / 10 | 1,693 / 1,764 |

**Read down each column separately.** The drawing and replay checks use different geometry, motion, and definitions of a flag. The waist route has the fewest drawing flags, yet it also intersects two standing drawings. The rear chest route had zero close arm approaches in the 50 mm replay, but passed through the trunk in 76 and 77 frames. No route avoided all conflicts.

- **Drawings** use 13 [synthetic profiles](rig-profiles.md) in standing and 16 pooled poses. A flag means a finite path touched or crossed a triangle of the body, including the trunk, pelvis, arms, hands, thumbs, head, neck and legs. Of 221 scenes per model start, 82 and 92 kept the whole drawing and all proposed starting points on the near side of the virtual wall. The table uses that subset. The published results also include the full counts. All 13 rear shoulder conflicts were inside the wall at both starts. Doubling the mesh circumference sampling from 32 to 64 left these conflicts unchanged. Four other routes changed some affected parts.
- **Replay** uses both climbs from the [CMU Graphics Lab Motion Capture Database](https://mocap.cs.cmu.edu/), funded by NSF EIA-0196217. One person, 120 Hz. We registered the middle profile's rigid torso, neck and head to the waist and shoulder markers, using the [shoulder frame](torso-markers.md). We retained the measured arms rather than substituting body dimensions from the mass label. A flag is a surface intersection with that torso, head or neck, or a gap of 50 mm or less to an arm or hand marker segment. This probe has no physical clearance interpretation.
- The original disjoint [replay screen](line-clearance.md) left 1,872 and 1,938 frames. Also excluding the torso, head, neck or any proposed starting point at or beyond the wall left **1,693 and 1,764 frames**, across 32 and 33 of 70 intervals. Only four and five intervals respectively remained complete. All routes use identical retained frames within each start. Original counts before this extra filter remain in the results. No missing frames were filled.
- Both model starts use 40 kg virtual equipment. They do not specify the size of the person. The harness, equipment volume, body tissue, line thickness, moving joints between samples, forces, strength, cost and ability to adjust the rig are outside this screen. The open drawing meshes can miss containment. A zero count cannot establish clearance or authorise use.

## Reproduce

Use Node.js, Python, NumPy, ezc3d and the quiet traces and verified clips from [the previous comparison](line-clearance.md). No marker tracks are stored in the repository. The dashboard uses only synthetic geometry for the rear view. Its projected lines remain visible through the body, and the red ring surrounds the computed surface hits. Offline tests independently check the intersection coordinates.

```sh
python -B -m scripts.torso_routes --original tmp/new-roll --raised tmp/new-raised --output tmp/new-routes.json
node scripts/test_torso_routes.js
python -B -m unittest scripts.test_torso_routes scripts.test_line_clearance desk.test_server
```
