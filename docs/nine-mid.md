# Does the tall model retain wall contact at 90 kg?

**Yes, in both virtual returns.** The model rose 508 mm and finished at 24 seconds. Its minimum wall force in the last second was about 3.2 N, down from about 18 N at 60 kg. The earlier 120 kg runs still stop at 22 seconds. These three samples do not tell us where the result changes between them.

[Two new results and four comparison rows](../project/nine-mid.json) | [Motion calculation](../scripts/nine_mid_cases.py) | [Comparison checks](../scripts/nine_mid.py)

| Tall wearer | Step | End | Time off floor after landing | Minimum wall force in final second | Foot support in final second |
| --- | ---: | ---: | ---: | ---: | ---: |
| 60 kg | 0.25 ms | 24 s | 31.75 ms | 18.06 N | 99.84 to 100.71% |
| 60 kg | 0.50 ms | 24 s | 31.00 ms | 18.04 N | 99.84 to 100.80% |
| 90 kg | 0.25 ms | 24 s | 44.00 ms | 3.21 N | 99.79 to 100.93% |
| 90 kg | 0.50 ms | 24 s | 43.00 ms | 3.18 N | 99.79 to 100.94% |
| 120 kg | 0.25 ms | 22 s | 54.25 ms | Unobserved | Unobserved |
| 120 kg | 0.50 ms | 22 s | 54.00 ms | Unobserved | Unobserved |

The 90 kg model lost contact twice after the first touchdown. The first 50 ms impulse was about 2.12 N s at both time steps. The peak force changed from 674 to 1,265 N when we halved the step, leaving the actual peak unresolved. Using the true simulated foot position still produced one accepted flat target with positive wall force.

## Which comparison counts?

The [earlier matrix](nine-return-matrix.md) has two tall wearer weights under the original rule. Here we simulated the 90 kg wearer on that same tall drawing. The 30.51 kg equipment estimate, revised pack at the 160 mm plane, return timing and wall requirement all stayed fixed. We excluded the separate flat-stance diagnostic because that relaxed the acceptance criterion. No contact-triggered timing change was applied.

The 90 kg model started with 22.99 mm of heel margin. In the static test at 99.5% vertical line support the outbound reading failed the stationarity check. Stepping back from full support gave a stationary reading with 5.91 N on the floor and a single usable pitch estimate. The moving model had its own independently calculated reference and fresh ascent for each time step.

We measured three things separately. Interruption time adds the intervals off the floor after first contact, up to the recorded stop or end. Minimum wall force covers every integration step during the last second of a completed trip. Foot support compares floor force over that same second with the initial tensioned stance. A return stopped before that second has no final support result.

This test concerns a single virtual shape and one added mass between earlier samples. It does not establish a weight cutoff, physical fit, actual landing loads or performance of the priced drive.

## Reproduce

Use the contact study environment with a fresh directory and output path. The summary verifies the recorded body, placement, return target and paired ascent, then compares against the earlier tall results.

```shell
python -B -m scripts.nine_mid_cases --folder tmp/mid-repeat
python -B -m scripts.nine_mid --folder tmp/mid-repeat --output tmp/mid-repeat.json
python -B -m unittest scripts.test_nine_mid
```
