# E06 — decision-relevant fidelity checkpoint

## Numerical refinement: the decisions survive

Compared 0.5 ms with 0.1 ms for the three cases that most needed scrutiny.
All three comparisons meet the previously declared **2 mm final-position and
2 N peak-tension** budgets, with unchanged terminal outcome/fault. All three
fine runs also meet the 0.001 J body, 1e-8 J rotor and 0.02 J interface gates.
These are numerical checks, not physical validation or safety margins.

| Case | Final-position difference | Peak-tension difference | Fine-run conclusion |
|---|---:|---:|---|
| Corrected clutch opening | 0.0594 mm | 0.374 N | Retains support and reaches fault hold; peak 1186.19 N |
| One eye 20 mm higher | 1.577 mm | 1.100 N | Still triggers body-tilt stop; 0.1332 m achieved rise instead of 0.5 m; peak 1866.45 N |
| Weak brake | 0.724 mm | 1.032 N | Still descends 225.3 mm after fault, beyond the inherited 150 mm bound |

The fine interface residuals are respectively 0.000773, 0.016161 and 0.008707 J.
The coarse asymmetric/weak-brake runs remain outside that energy gate even
though their decision outputs compare closely. Use the fine evidence for those
cases. Refinement did **not** fix the underlying controller or weak-brake design.

Saved campaigns: `simulation/results/e06-refined/` and
`simulation/results/e06-weak-brake/`; independent comparison reports are in
their corresponding `*-audit/` directories. Each fine case took 123–129 s on
this host while other validation was active; the normal coarse cases took
about 27–48 s. This is usable offline review, not real-time operation.

## Which physical details matter?

The E04 brake-side inertia and disconnect interlock changed the failure
behavior materially and were retained. The earlier 0.002 kg·m² retained inertia
was incompatible with the examined compact brake/gearbox-side topology.
The corrected 0.06 kg·m² partition is still provisional, but at least includes
the scale implied by a published brake rotor inertia.

For distributed axial waves, ran **60 independent frequency/length/material
screens**, with 16- and 64-segment references and a closed-form continuum
comparison. See `simulation/results/e06-wave-relevance/summary.json` and
[the declared refinement plan](e06-refinement-plan.md).

- At 3.4 m length and frequencies up to 10 Hz, the largest static/continuum
  impedance discrepancy over the screened material range is 0.0445%, equivalent
  to about 0.36 N on an 800 N small-signal force scale. This supports retaining
  the reduced law for **slow, short, tensioned motion in that regime**.
- At 3.4 m and 100 Hz, a screened softer/heavier line gives 4.58% discrepancy.
  Fast events cannot be justified by the low-frequency result.
- At 16–25 m and high frequency the response can change sign or approach
  resonance/antiresonance. The 1% refinement trigger is exceeded in multiple
  cases. Static reduction is not justified for arbitrary long-line rapid events.
- The 64-segment discrepancy is smaller than the 16-segment discrepancy, but
  not uniformly tiny near resonance. The continuum comparison, not agreement
  between two coarse meshes, is the reference for the screen.

The force-scale translation is an impedance interpretation, **not a simulated
impact peak**. The linear screen omits slack, moving material boundaries,
nonlinear friction, contact and damping. A 30 ms brake response can contain
higher-frequency content; these screens do not fully bound that spectrum.

## Retained and deferred detail

Retain the explicit split inertia/interlock and finer timestep where required.
Do not enable a new distributed contact solver in the ordinary short-ascent
path merely to increase apparent sophistication. Keep the existing distributed
models available for regimes that need them, but do not call their standalone
tests a joined moving-body qualification.

Higher-fidelity coupling remains required before claiming long-line rapid
payout, slack pickup, impact/launch or a general brake-fault envelope. That work
is recorded in the R14/R15 and R27/R28 integration priorities. E06 closes this
bounded relevance/refinement investigation, not every future fidelity question.
