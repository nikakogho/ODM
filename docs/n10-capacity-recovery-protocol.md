# N10D.2c capacity recovery correction and comparison protocol

The first retained continuous bench omitted capacity activation from an open
friction mode. The correction uses signed pad-contact/thermal-cutoff surfaces,
advances a bounded right bracket, and reselects actual friction. A positive
capacity in an open mode is now rejected at interval validation. An exactly
flat thermal cutoff does not count as recovered capacity. Tests include moving
and stationary contact onset, analytical cooling, and the old hot/no-cooling
case. No artificial minimum brake torque is introduced.

Pneumatic finite-difference derivatives now use explicit kg/m/m/s scales.
The old one-metre position floor crossed the pad branch at a 40 nm compression.
The replacement matches the analytical contact/pressure derivative. This changes
Newton derivatives, not the physical contact law or integration tolerances.

## Retained intermediate results

`work/n10-capacity-recovery-tests-v1` has 52 tests with one failure: an exactly
flat thermal cutoff incorrectly triggered recovery. That boundary is corrected
after this receipt. The receipt is not overwritten or marked passed.

The v2 normal and blocked-exhaust benches finish (174.683 s and 191.251 s).
The finer normal case finishes in 259.330 s. The earlier blocked-case timeout
is thus not a continuing solver barrier in this reduced fixture.
However, `work/n10-supported-pneumatic-comparison-v2` fails its raw force check
at the contact-onset frame: x = -2.71e-20 versus +2.71e-19 m gives 4.94 versus
0 N. All smooth fields pass, including event times (5.07 ns maximum difference).
The non-adhesive Kelvin-Voigt law has a damping-force jump at first contact.
The failure is retained; it is not a licence to widen force tolerances.

## Prospective dense-v1 comparison (declared before v3 runs)

- Same 120 kg fixed-winch fixture, 0.35 s horizon, 0.06 s power removal.
- Same normal/refined tolerances 1e-7/1e-8, right brackets 10/5 ns, maximum
  solver step 0.5 ms, 120 s interval and 600 s case review budgets.
- Add the blocked-exhaust refined case, not just normal refinement.
- Save actual dense solver states at 351 common clock points, 1 ms apart.
  They are not linearly interpolated replay frames or additional solver steps.
- Require all common-clock samples, smooth event fields, all other force
  frames and every right-side contact bracket to pass the existing budgets.
- Raw force at the pre-activation root is retained as a diagnostic, not a
  pointwise convergence claim, only if BOTH samples are explicitly labelled
  pre-activation and lie within 1e-12 m of the x=0 discontinuity. A corresponding
  right-side bracket is mandatory. No exclusion applies to common-clock samples.
- Keep the existing force budget (2 N + 0.5%), motion/event/heat budgets and
  1e-5 J global energy gate. Also check energy at every new dense sample.

This verifies a temporal reduced supported bench, not spatial convergence,
settling, a real PFS47 response, the swivel assembly, or safe human support.
Blocked exhaust is expected to expose continued descent; numerical completion
is not device success. Valve lag/pilot power, wear, moving housing and the
remaining electrical fault paths remain separate open work.
