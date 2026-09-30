# N10 rotor synchronization question

The third-cycle preflight and bounded two-second passive wait do not satisfy
the existing 0.001 rad/s relative-speed guard. Sampled gearbox velocity changes
sign while the brake holds the drum, consistent with backlash oscillation.
Do not relax the guard, erase speed, repeatedly wait without a prediction, or
assume a finite-response tooth clutch can catch an instantaneous zero crossing.

First derive an independent five-state motor/gear/current subsystem for the
fixed housing, open clutch, held drum. Under those explicit constraints, motor
and gear axial inertias, the same backlash/loss law and isolated snubber form
a closed subsystem. Compare it against **all 201 actual samples** of the saved
8-to-10 s full-plant waiting experiment: positions <=1e-6 rad, rates <=1e-4 rad/s,
current <=1e-5 A. Require an independent mechanical/electromagnetic energy ledger
and two reference tolerances. This is not a moving-housing reduction.

Only after that parity, explore motor-powered synchronization with mechanical
clutch capacity held at zero and the holding brake applied. The runtime already
separates clutch capacity from electrical isolation; the service driver simply
has not used this combination. Keep current/voltage finite and record supplied
electrical work. Any reference-designed controller needs a full common-runtime
test, refinement, persistent-state join and fault rejection before it can drive
the next service cycle. Exact gear feedback remains an N12 sensor dependency.

Use at most two seconds per reference synchronization attempt and a 120 s
total computational review budget; preserve every failed candidate. Require
the unchanged speed/current/mesh guards continuously over a final 100 ms window,
not one sampled crossing. This tests readiness, not the unmodelled tooth phase,
actual clutch actuator time or a catalogue engagement guarantee.

## Independent reference result

`work/n10-rotor-sync-reference-v2` reproduces all 201 full-plant wait samples
within the declared gates. Maximum motor/gear angle errors are 3.314e-8 /
1.149e-8 rad; rate errors 5.358e-6 / 3.137e-6 rad/s; current 1.440e-7 A.
The two reference tolerances agree more tightly and close their energy ledgers
to 2.565e-14 / 1.329e-15 J. Three analytical/current-feedback/inventory tests
also pass. V1's native-float conversion error is retained as a tool failure.

All three naive non-collocated output-speed/position feedback candidates fail
the final 100 ms readiness window; two also fail the strict 1 nJ reference
energy gate. The feedback excites rather than damps backlash oscillation.
No candidate is selected from that search (103.045 s total). The positive
`passed` field applies only to **full-plant coast parity**, not synchronization.

Next test a passive zero-terminal-voltage motor-braking reference. Powered
zero-current demand is not the same thing: it cancels back-EMF and does not
provide that damping. A successful reference would require an explicit
zero-voltage actuation mode in the actual common electrical port, an open
mechanical clutch, retained holding brake, current/energy checks and finite
hardware-interface feasibility. It is not permission to short real hardware.

The passive zero-terminal-voltage reference also fails the two-second readiness
window at both tolerances, despite correct energy accounting (errors below
6.9e-15 J) and zero supplied work. The motor stops, but the disconnected output
gear still traverses backlash at about 0.0038 rad/s. Thus a motor-only passive
brake is not yet a demonstrated short synchronization sequence. No actuation
mode is inserted into the common runtime from this failed candidate. Four
reference tests pass; the complete comparison/search takes 27.538 s. See
`work/n10-rotor-passive-reference-v1`.

A final motor-only reference tests collocated motor-position/speed feedback,
not the failed backlash-separated output feedback. Declare output-equivalent
position gains 100 and 1000 Nm/rad, damping twice sqrt(K times reflected motor
plus output inertia), the same +/-1 A bound, two-second duration and final
100 ms readiness gates. Run both reference tolerances; 120 s total budget.
The motor angle reference is its actual initial angle. No state is reset, and
terminal electrical work remains in the independent ledger. Passing would
justify a common-runtime synchronization join, not a finite tooth-clutch claim.

The 100 Nm/rad collocated pair also fails readiness: output gear motion remains
about 0.00380 rad/s in the final window, with zero mesh torque then. Its energy
errors are below 4e-15 J and both tolerances agree. The 1000 Nm/rad case reaches
the 120 s total reference budget before a completed receipt, so it has no
performance verdict (`work/n10-collocated-sync-v1`). Stop blind motor-gain
searches: the evidence consistently identifies motion in the uncontacted
backlash gap. A finite synchronizing/friction interface or explicitly designed
flank capture is a hardware/control architecture question, not a speed reset.
