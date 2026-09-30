# N10 inlet topology: no free ideal check valve

30 September 2026. The current common mission retains its one-way supply
assumption. The alternative below is not silently inserted into that history.

## Real-part check

The [Festo H-QS-4 sheet](https://ftp.festo.com/public/PNEUMATIC/SOFTWARE_SERVICE/DataSheet/EN_US/153462.pdf)
lists 0.1 bar minimum opening differential, 0.2 bar closing differential,
5.3 g, and 0-60 C ambient. Its 10 bar operating limit is not a justification
for zero opening loss; the closing value is not a constant forward-flow drop.

The [SMC AKH/AKB catalogue](https://www.smcworld.com/catalog/en/flowcontrol/AK-E/6-7-p0784-0794-ak_en/data/6-7-p0784-0794-ak_en.pdf)
gives 0.005 MPa cracking pressure, but explicitly distinguishes first opening
from full opening. It permits leakage, warns about throttled-inlet instability
and incomplete closing under slow pressure changes, and limits fluid/ambient
temperature to -5 through 60 C. It therefore does not establish the ideal
one-way seal or hot-gas compatibility assumed by the current candidate.

Both relevant PDF tables were rendered and visually inspected. Source files
and hashes are in `work/n10-inlet-sources-v1/provenance.md`. No part is selected,
priced, ordered or represented by a measured flow curve.

The earlier **hypothetical** low-side regulator envelope was 595000 Pa gauge;
the required release pressure is 586054.37 Pa. Their 8945.63 Pa difference
is smaller than the Festo opening differential. A necessary reopening screen
at that low-side coordinate misses by 1054.37 Pa. The SMC cracking value
leaves only 3945.63 Pa before additional flow losses. These are not predictions
of final trapped pressure: a check valve can close, leak or have hysteresis,
and cracking pressure is not a complete flow law. The envelope itself still
contains assumed droop/creep, not a verified regulator worst-case specification.

## Explicit alternative and evidence

Use a bidirectional caliper inlet passage while open, retaining its finite
valve fractions and the same effective restriction. Reverse transfer carries
the **chamber's** upstream enthalpy back to the manifold. This is a different
physical topology, not permission to discard pressure losses or assume every
solenoid valve works backwards. A suitable rated valve/path remains to be
identified. The upstream regulator law is unchanged and still one-way.

`work/n10_bidirectional_inlet.py` changes only this signed transfer. Four
focused tests pass in `work/n10-bidirectional-inlet-tests-v3` (0.830 s): exact
old forward/closed limits; 100 reverse-state conservation cases; stuck-open
and invalid controls; and a two-resolution, two-second fixed-volume reverse
transfer with conserved mass/energy and nondecreasing total gas entropy.
The held piston constraint does zero work; this is not a moving housing test.

The first full-state reference test failed because automatic numerical
Jacobian estimation perturbed stationary bookkeeping coordinates outside the
gas domain. Its exact source/receipt is retained at `8331d111`. The corrected
test integrates the four actual gas stores with an explicit bounded numerical
Jacobian, leaving the prescribed stationary coordinates unintegrated. No
pressure/temperature/conservation limit was relaxed.

`work/n10-bidirectional-arming-v1` repeats the existing 3 s charge / 10 s release
experiment at both tolerances and maximum steps. All numerical, sampled
temperature and readiness gates pass in 82.959 s total, unchanged sources.
Readiness is about 10.34 s; sampled peaks remain 369.790 K manifold and
344.127 K active chambers. Wrapper restoration is confirmed.

Crucially, all 6979 tight-run release samples retain forward pressure gradient
(minimum 2965.25 Pa). This is a forward-limit arming witness, **not** an actual
reverse-flow mission. Return flow is exercised by the separate closed-pair
reference. Exhaust, regulator disturbances, repeated duty and the full finite-
battery mission still need the bidirectional topology and time/refinement gates.

## Decision

Retain bidirectional supply as the simpler explicit topology candidate.
Do not procure an unqualified check valve merely to justify the original
one-way law. First finish/document the frozen whole-cycle experiment, then
join a parameterized topology option and test reverse-gradient disturbances
and the common sequence. Finite caliper-body heat storage, realistic valve
ratings, moving gas and full assembly qualification remain open.

## Parameterized common-runtime join

`n10_pneumatic.Parameters.bidirectional_supply` now selects the topology
explicitly; default false preserves the historical forward law. The true
case uses the actual upstream temperature for signed supply enthalpy and
resolves near-equal reverse pressure in its numerical Jacobian steps. It is
owned by the model/restart, not a hidden global monkeypatch in the mission.
Missing or non-boolean topology input cannot be silently restored as a new
qualified checkpoint. Historical physical-source manifests remain unchanged
and are not waived to load old traces under the new law.

Thirty-two selected new/legacy checks pass in 62.218 s at unchanged sources
(`work/n10-bidirectional-common-tests-v4`). This includes the separate delta
oracle, exact common-bank RHS/energy identity, actual 2 ms reverse-flow
transients at two tolerances/maximum steps, their real brake event and event-
clock agreement, and exact restart/next-step reproduction. The first test
attempts incorrectly passed the full bank vector to the air-only adapter,
expected excessive step shrinking at a large pressure gap, and assumed a
mode-free transient. Those failed fixtures/assertions and fixes are retained;
the actual hybrid event is now followed, not suppressed or clipped away.

The fresh common mission uses `--bidirectional-supply --budget-s 5400`, with
the same 3 s charge, 10 s release wait, restricted inlet, 10 ms intervals,
fixed-bank Jacobian, +0.4 m paid-line travel and all earlier service gates.
Positive travel here is **line payout/lowering**, not an ascent. The new
sampled release-persistence check covers pressure, clearance, open mode and
zero capacity over motion/settling. This implementation/test checkpoint is
not a completed new mission or manufactured valve qualification.
