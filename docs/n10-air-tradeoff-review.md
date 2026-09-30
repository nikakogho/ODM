# Air-system decision after finite-wall tests

The catalogue-based design currently has a genuine tradeoff, not just a solver
problem. Fast flow releases the modeled calipers but heats the gas. A permanent
tenfold smaller regulator restriction allows a pressure/temperature-passing
closed-inlet charge/fault case with sufficient hypothetical heat transfer.
That result alone did **not** show that the required release pressure had
been reached, or that four calipers could release promptly.

Restoring all four finite calipers in the continuous 3.6 s cycle exposes this
distinction. The medium-cooling restricted pair completes and passes all
numerical gates, but its late-release pressure minimum is only **290.172 kPa
gauge**, versus the required 586.054 kPa. Its manifold stays below 373.15 K,
but chamber gas reaches 376.252 K and fails the deliberately conservative
all-gas screen. The stronger-cooling pair is numerically incomplete. These
results are retained in `work/n10-wall-restricted-cycle-v1`; no full actuator
qualification follows from the closed-inlet candidate.

The 373.15 K limit is sourced for the Festo vessels. Applying it to every gas
channel in the screen is conservative, **not evidence that the selected brake
has that exact published temperature rating**. The latter is still unresolved.
Separating vessel and caliper limits must not be used to excuse inadequate
release pressure or label an unknown temperature rating as passed.

## Next useful question

Check the common-runtime one-active-line sequence (two released calipers,
the other two still applied) and the actual pressure-ready timing, not another
identical four-at-once retry. If additional precharge/arming time is necessary,
it must be explicit on the same clock with retained tank/wall/battery states.
It is not a free initial pressure/temperature reset and may change usability.
Do not change a fixed mission timing requirement just to pass. A warmup or
arming delay is a new declared candidate to compare, not an old pass.

The assumed 0.14 L chamber dead volume remains provisional. The catalogue's
air-volume statement does not identify its reference pressure, so a smaller
physical dead volume cannot be asserted as a measured fix. A future sensitivity
comparison must retain both interpretations and enforce geometry constraints.

## Public cost reality check

The manufacturer currently displays **$677.28** for one PFS47AF 4004-0222;
four list at **$2,709.12** before any other parts, tax, delivery or import
charges. The extracted price row does not separately state a currency code;
stock and delivered price have not been verified. This is a displayed listing,
not a supplier quote or a buying recommendation. [Manufacturer product page](https://www.wcbranham.com/brakes-caliper-disc/pneumatic-spring-applied-brakes/pfs47-series/4004-0222).

That concrete cost and the incomplete 66.743 kg package undermine any casual
claim that the present catalogue route is cheap and compact. They do not prove
that a different or custom design is impossible. Keep this as a conditional
simulation comparator, preserve the unbought-part design freedom, and include
the cost/mass issue in N15 rather than quietly calling the parts selected.
No contact, order or payment has been made.

A bounded [electromagnetic-brake comparison](n10-electromagnetic-brake-comparator.md)
checks removal of the air system against actual output-brake mass and inertia.
The three examined N-family sizes increase total equipment mass; they are not
adopted. This does not establish that the existing pneumatic route is optimal.
