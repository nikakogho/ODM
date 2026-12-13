# What happened when the balance changed mid-climb?

**The lower point stopped pushing before the simulated tilt fault.** At 120 kg the first saved frame with zero lower pressure was at 2.18 seconds. The tilt fault appeared at 4.00 seconds. Both points first showed zero pressure together at 4.70 seconds, after the fault. Reversing the same imposed moment produced a completed climb and hold. These are diagnostic observations. The full verification did not pass.

| Simulated person and change | Lower point below 10% | Lower point unloaded | Tilt fault | Both unloaded |
| --- | --- | --- | --- | --- |
| 120 kg unchanged | Never | Never | None | Never |
| 90 kg positive | Never | Never | None | Never |
| 110 kg positive | 2.02 s | 2.42 s | 5.28 s | 6.06 s |
| 120 kg positive | 1.88 s | 2.18 s | 4.00 s | 4.70 s |
| 120 kg negative | Never | Never | None | Never |

Times are first observations at 20 ms intervals. Unloaded means zero normal reaction at that wall contact. The lines remain attached. Once the simulated body turns over, lower and upper refer to their starting labels. Later force spikes and reported terminal states do not establish effective stopping. The positive 110 and 120 kg cases also reached the contact utilization limit.

## What changed

Use the [shared pair](span-motion.md) and the same calibrated starts, with 66.743 kg of estimated equipment in addition to each person mass. Apply a pure external turning moment to the lower body about the world X axis. It rises from zero at 1.50 s to the signed person mass times gravity times 0.025 m at 2.50 s along half a cosine wave. It remains there. A positive change asks the wall force to act higher for the original motion. This does not move a person or model how a person's posture changes. The [force balance calculation](span-bounds.md) separately asks whether any pressure split could preserve the original motion.

## Which checks passed?

- The [plan](../work/span-disturbance-v1/protocol.json) and [extra nominal control](../work/span-disturbance-v1/control.json) cover eight trajectories. The zero case at 120 kg exactly reproduced both nominal hashes. All eight matched the nominal starting configuration, contact coordinates and first 76 saved body frames through onset. Integrated impulse and timing passed.
- The [first report](../work/span-disturbance-v1/summary.json) compared live Python tuples with JSON lists for coordinates and frames. Both checks failed even on the exact zero control. The [original implementation](https://github.com/nikakogho/ODM/blob/80b27843/scripts/span_disturbance.py) is preserved. The [single repeat](../work/span-disturbance-v1/verification.json) compared canonical JSON digests. All eight complete sensor and frame hashes repeated exactly.
- The [repeat report](../work/span-disturbance-v1/verified.json) has **verified = false**. Reconstructing both forces from body poses matched the total wall reaction at every paired timestamp. Six records failed equal frame and sample counts. The [campaign](../simulation/scripts/run_e04_campaign.py) appends a final frame after advancing, while the [solver](../simulation/src/odm_sim/stage12a2_owned_kernel.py) records regular samples and successful completion before checking fault termination. This can leave an extra frame at termination, including a repeated timestamp. The repeat retained paired data only. Its four fault histories end up to 10 ms before the terminal state. The reversed runs end at the reported time. Their full tail arrays were not retained to check the mismatch directly. No missing force is filled in.
- Both positive high-mass runs showed the same event sequence at 0.5 and 0.25 ms. **Each coarser run exceeded the body and interface energy limits.** The finer runs passed those checks. The original two-resolution acceptance criterion therefore failed. The negative 120 kg case passed the energy and motion comparison at both resolutions. It still has the count mismatch. The 90 kg change and zero control each have one resolution.

Stop this experiment with the mismatches recorded. Keep the prepared replay as a reference and leave robustness open. No claim of physical fit, human use or coverage between the tested cases.

A [separate check of 16 intact logs](frame-audit.md) shows examples of both terminal frame patterns. It cannot recover missing records from this experiment.

Run `python -B -m unittest scripts.test_span_disturbance scripts.test_span_bounds` to check the saved evidence offline. [Experiment code](../scripts/span_disturbance.py) · [Control result](../work/span-disturbance-v1/control-result.json).
