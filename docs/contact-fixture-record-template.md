# Contact/harness fixture — physical record template

Blank template. **No physical measurements have been taken.** One record per
case and repeat; keep raw readings and failed/aborted cases. See the
[test specification](contact-fixture-test-plan-2026-10-23.md) for criteria.

| Metadata | Actual entry |
| --- | --- |
| Case ID / revision / UTC date | |
| Facility / responsible engineer / operator | |
| Approved drawing / method / installed-load limits | |
| Person / equipment measured masses and uncertainty | |
| Measured COM coordinates and method | |
| Actual eye, anchor, strap and roller coordinates | |
| Webbing, fitting, wheel, bearing and termination IDs | |
| Sensor and calibration IDs / installed uncertainties | |
| Geometry-based prediction file and hash, made before loaded comparison | |
| Raw data / synchronized video file names and hashes | |
| Repeat number / target rise / hold start and end times | |

Log force data in newtons and geometry in metres. Preserve the logger's raw
export; do not replace it with only average values. Required channels:

- `time_s`, `line_left_N`, `line_right_N`.
- `seat_left_N`, `seat_right_N`, `upper_left_N`, `upper_right_N`.
- `roller_low_left_normal_N`, `roller_low_left_vertical_N`, and the same pair
  for `low_right`, `high_left`, `high_right`.
- `back_normal_N`, `back_vertical_N`.
- `catch_person_N`, `catch_equipment_N`.
- Synchronized body poses, actual strap endpoint/contact positions, floor/catch
  clearances, operator-contact and other-support observations, and event flags.

Positive line/strap values mean tension. Roller normal is compression away
from the wall; back normal acts wallward on the person surrogate. Vertical
contact channels are positive upwards **on the moving body**. Record any
instrument sign conversion explicitly. Do not zero away a loaded catch.

| Acceptance entry | Measured result / uncertainty / pass, fail or inconclusive |
| --- | --- |
| Unloaded catches and no other support | |
| Positive contact/strap loads, >=10% each row, pair symmetry | |
| Predicted/measured channel comparisons | |
| Separate person force and pitch-moment closure | |
| Separate equipment force and pitch-moment closure | |
| Wall and back vertical friction limits | |
| Relative movement, strap migration and angle drift | |
| Repeatability against the other two cycles | |
| Force thresholds, clearance, damage and dropout checks | |
| Final result and permitted next stage | |

If stopped: record first trigger/time, measured loads, observations and how
the specimen was unloaded. Changes create a new case revision. Do not erase
the unsuccessful case or retrospectively widen its acceptance limits.
