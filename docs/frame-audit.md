# What can an extra final frame mean?

The simulation saves an animation frame after each output interval and when the run ends. The sensor stream has its own recording rule. The [archived check](../work/frame-audit-v1/summary.json) distinguishes three cases in 16 intact logs.

| Final record | Runs | Treatment |
| --- | ---: | --- |
| All frames paired with readings | 10 | Match on time, position, velocity and fault |
| Exact final frame repeated | 2 | The earlier copy already has a reading |
| Fault ended between readings | 4 | Retain the final pose without assigning a sensor reading |

The [checker](../scripts/frame_audit.py) skips the initialization record before the second time-zero sample. It rejects missing interior samples, inconsistent states, changed cadence and unexplained extra frames. All 16 sensor histories match previously published digests. The ten shared-spacing records also have earlier full-frame digests. The six earlier comparison files have initial-frame digests only.

A repeat occurred in the old 90 kg fixed-height run and the 120 kg shared-spacing run at 0.25 ms. The four other fixed-height failures stopped between samples. None of the seven 0.5 ms shared-spacing animations required correction.

These are other runs with complete local logs. They explain how the [later count discrepancies](span-disturbance.md) can arise. Their classifications cannot be assigned retroactively to the six incomplete records. Preserve future raw traces locally until the check has run.

Run `python -B -m unittest scripts.test_frame_audit` offline. With the original local traces in `tmp`, run `python -B -m scripts.frame_audit --output tmp/frame-report.json` with a fresh output path.
