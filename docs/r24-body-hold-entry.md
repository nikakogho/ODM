# Body-aware hold entry

The legacy controller can qualify a quiet reel and hook without checking the
person or chassis. The aligned geometry helped this specific fixture, but is
not a general fix for that blind spot.

The optional `rigid-lifecycle-v2` body guard requires a complete set of linear
and angular speed magnitudes, a sample timestamp and explicit thresholds.
Every modeled body must be below both thresholds and the observation must be
fresh before the controller can accumulate its existing quiet dwell time.
The current configured runner supplies exact simulated body velocities at the
current physical time. This is explicitly an ideal observation, not a noisy
IMU or estimator model. The guard itself rejects stale/future/malformed inputs.

After hold has already latched, loss of eligibility resets the quiet timer and
is visible in telemetry, but does **not** release the brake. A loss of quiet
motion cannot itself justify removing support. The telemetry separates latched
braking from current motion qualification. This is not yet a complete fault
response or recovery policy.

Old v1 documents retain their original reel-only behavior. New v2 documents
must supply all `body_hold` fields (maximum linear speed, maximum angular speed
and maximum age); unknown fields or invalid limits are rejected. The default
example limits are provisional 0.05 m/s, 0.05 rad/s and 2 ms, not safety limits.

Initial focused tests check quiet-reel/moving-body rejection, dwell after motion
ceases, continued braking after renewed motion, all-body thresholds, stale
data and digital-clock sampling. The first v2 roundtrip test incorrectly
compared Python tuples to parsed JSON lists; it is retained as a test failure,
not presented as a physical simulation failure.

The repaired fresh full experimental regression passes 298 tests with unchanged
sources (`work/r24-body-guard-regression-v2`). The failed 297-test v1 report is
retained. The two matched 20 ms launch runs pass exact complete-state,
supervisor and energy-reference parity, while guard telemetry actually rejects
body motion. This establishes pre-capture noninterference, not a full
post-capture closed-loop campaign. `work/r24-body-guard-parity20ms-v1`.
