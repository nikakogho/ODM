# N10 single-surviving dump-channel screen

Question: can one 4 ohm switched branch support the same full-battery 0.4 m
descent that a 2 ohm bank completed? Retain the open/hot whole-bank failures.
This is an electrical/thermal sensitivity experiment, not a redundant hardware
qualification or permission to continue after a detected fault in reality.

Candidate topology: two independent 4 ohm branches in parallel; each branch is
two 2 ohm resistors in series. One branch unavailable leaves 4 ohms. Reuse the
already inspected four-resistor catalogue comparator, but do not assign its
part identity to the provisional one-node thermal model. At 59 V, one branch
dissipates 870.25 W when on, 435.125 W per resistor. Case temperature, interfaces,
heatsinks, switching losses, component tolerances and protection independence
remain unqualified. The catalogue's 600 W depends on case temperature.

Use the same current plant/controller, same full-battery start, same 59/58 V
switching and 4 s profile. Only equivalent resistance changes 2 to 4 ohms, and
the *assumed* active thermal capacity/conductance halve (150 to 75 J/K; 4 to
2 W/K) to represent half the example bank. Unused hardware does not disappear
from a future package inventory. The inherited 300 C thermal trip is not a
Vishay limit and this screen cannot qualify a real resistor's thermal duty.

Require normal/refined agreement with the unchanged sink-service gates, current,
energy, complete sample grid and actual brake-transfer phases. Declare 1,200 s
per run; a budget failure triggers review. Reuse the same interval solver and
actual switch events. If this degraded equivalent fails, retain it and review
branch resistance or available descent envelope without changing fixed user
requirements. Do not infer independent-channel transient behavior from a
single equivalent switch; that join requires separate state ownership later.

The first full normal run completes all 4 s and all declared single-run gates,
874.463 s wall. Dump heat is 318.923 J and chemical consumption 616.503 J.
This is an actual switched 4-ohm result, not the previous 2-ohm result scaled
algebraically. Refinement remains running; no paired or hardware-redundancy
claim is made at this checkpoint.

The refined run now completes in 1,150.857 s and its paired comparison passes.
All 401 common samples and events satisfy the original sink-service limits.
This supports the surviving-branch **equivalent-circuit** sizing in this short
120 kg supported mission. It still does not supply independent switch states,
common-cause protection, catalogue thermal duty, heatsink fit or long descent.
