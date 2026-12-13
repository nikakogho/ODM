# Why one tilt warning appeared in two different frames

**The recorded angle was already over the model limit at 4.00 s.** The pose and the sensor sample agree on position and velocity. They carry different status labels because the animation captures the incoming state and the sensor records the result of the controller update at that same time.

| 120 kg changed case | Lower body angle from reference | Frame label | Sensor label |
| --- | ---: | --- | --- |
| 3.98 s | 0.193350 rad | Ascent | Ascent |
| 4.00 s | 0.200318 rad | Ascent | Tilt fault |
| 4.02 s | 0.207579 rad | Tilt fault | Tilt fault |

The model compares the angular deviation to 0.20 rad. At tick 32,000 the [campaign](../simulation/scripts/run_e04_campaign.py) has just advanced to 4.00 s and records the [current frame](../simulation/src/odm_sim/stage12a_shared_timeline.py). The next call to the [physics step](../simulation/src/odm_sim/stage12a2_owned_kernel.py) evaluates the tilt check for that same tick. It updates the status and records the sensor data before advancing the body again. The controller runs every 40 ticks. The animation shows one frame per 160 ticks.

The 0.02 s spacing is the time between saved frames. It does not establish a delay in a physical controller. At 110 kg both records already report tilt at 5.28 s. We cannot infer exact continuous crossing times from these samples.

## What the independent check preserves

The [audit](../scripts/phase_boundary.py) read four complete local traces after checking their published digests. All 1,889 paired timestamps agree on the centre of mass and velocity. Six phase labels differ. All four records have a release-to-ascent transition at 1.10 s, one control starts settling at 5.44 s and the 120 kg changed case starts the fault at 4.00 s. Only that last transition has different fault codes.

The [event records](../work/phase-boundary-v1/summary.json) keep both labels, the lower body orientations and the reference orientation. [Independent checks](../scripts/test_phase_boundary.py) reconstruct angles from quaternion dot products. Run `python -B -m unittest scripts.test_phase_boundary` from the project root.

The [original verification](span-refine.md) still fails its requirement of identical fault labels. Its planned combined timeline remains unpublished. Future recordings should explicitly identify the status before and after each controller update. No simulator logic was changed for this diagnosis.
