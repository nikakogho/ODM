# What moved during the climb?

**The load rose past the half-metre target, settled back and finished in a brake hold.** The seven preattached runs model two lines pulling a pair of connected rigid bodies. A controller chooses where an ideal pad pushes against the wall. The recorded point moves. These runs have no feet, walking motion, fitted pad surface or measured human pose. They do not simulate the later roller fixture.

| Person mass | Frames | Hold first seen | End | Final rise | Overshoot | Peak single-line tension |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 60 kg | 543 | 9.50 s | 10.835 s | 495.5 mm | 69.2 mm | 634.6 N |
| 70 kg | 537 | 9.38 s | 10.710 s | 496.0 mm | 66.2 mm | 685.0 N |
| 80 kg | 532 | 9.28 s | 10.605 s | 496.5 mm | 63.5 mm | 735.3 N |
| 90 kg | 527 | 9.18 s | 10.510 s | 496.9 mm | 61.2 mm | 786.4 N |
| 100 kg | 523 | 9.10 s | 10.425 s | 497.2 mm | 59.2 mm | 837.7 N |
| 110 kg | 519 | 9.02 s | 10.350 s | 497.5 mm | 57.5 mm | 888.8 N |
| 120 kg | 516 | 8.96 s | 10.285 s | 497.7 mm | 55.8 mm | 940.2 N |

All runs include a separate 66.743 kg comparison load. Each mass starts in its own initialized state. These are sampled cases. Interpolating between people would create an untested scenario.

## Reading the [replay data](../project/motion-replay.json)

- Positions are in world metres. X runs laterally, Y up and positive Z towards the wall at Z = 8. The combined centre of mass stays about 440–444 mm from the wall. This distance does not measure the space around a body.
- `lower`, `upper` and `com` are the lower, upper and combined mass centres. Each rigid body includes some equipment. `lower_q` and `upper_q` are local-to-world Hamilton quaternions ordered [w, x, y, z]. `joint` comes from the saved local offsets and rotations. The two independent joint reconstructions differ by less than 2 × 10⁻¹⁴ m before rounding.
- Each line runs between its recorded eye and fixed anchor. The anchor coordinates are approximately [±0.746605, 4.480700, 7.977450]. `left_n` and `right_n` are tensions in newtons. `wall_n` is the magnitude of the negative-Z wall reaction. `cop` is its world centre of pressure. Subtract `com[1]` from `cop[1]` for the relative contact height.
- `t` measures elapsed seconds. `rise` is the combined centre's change in Y from the first frame. `vy` is its recorded vertical velocity in m/s. The export retains every nominal 20 ms frame and each exact terminal time. Run-level peaks use the archived 0.5 ms integration summaries. The largest peak tension difference from the displayed frames is 0.402 N.

## Verification and timing

The [exporter](../scripts/motion_replay.py) checks the [October review](../work/contact-first-report-v1/summary.json) and original file hashes before selecting seven nominal, fault-free runs. It joins frames to samples by elapsed time and checks absolute time, position, velocity and both tensions. Each file contains two initial samples differing only in target tensions. Treating these as separate frames would shift the wall history by one sample. The export keeps one initial sample.

The [frame recorder](../simulation/scripts/run_e04_campaign.py) and [supervisor](../simulation/src/odm_sim/stage12a2_owned_kernel.py) record different sides of the control update. The export preserves `phase` and `brake` alongside `supervisor_state` and `supervisor_brake`. Their phase labels differ on 13 of 3,697 timestamps. The supervisor first reports ascent at 1.10 s and the frame stream at 1.12 s. The table, `ascent_start_s` and `hold_start_s` use the first observed frame in each phase.

No new integration or extrapolation was performed. Vector positions are rounded to eight decimal places, quaternions to ten, forces to six and rise and vertical speed to nine. [Offline checks](../scripts/test_motion_replay.py) verify byte-for-byte regeneration, mass-weighted positions, contact data, phase timing and rejection of conflicting samples.

```powershell
python -B -m scripts.motion_replay --output project/motion-replay.json
python -B -m unittest scripts.test_motion_replay
```
