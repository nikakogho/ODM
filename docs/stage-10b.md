# Stage 10B — guides, terminations, traction capstan and storage

## Decision

**Development gate passed: 18/18 model checks, 35/35 focused tests and 450/450
tests in the complete repository regression.**

Stage 10B closes the bounded Stage 10 cable-system development gate. It adds
guide contact, series termination compliance, traction-capstan capacity, a
separate helical storage spool, distributed dynamic impedance and unilateral
slack pickup. A validated low-frequency reduction is reintegrated into the
supported Stage 9B-3 motion model.

This is still simulation-only. It does not authorize physical motion, support
release or human use, and it is not a hardware prediction.

The canonical result is
`simulation/results/stage_10b/candidate_guided_capstan_storage_reintegration`.

## Topology and why it matters

The loaded line uses a constant-radius traction capstan. The separate storage
spool sees only a declared `40 N` tail tension. Consequently, changing the
storage layer radius changes winding speed and energy but cannot silently
change the high-side drive torque. A grooved guide keeper is an explicit gate.

This fixes a major conceptual problem in a single loaded storage drum: layer
radius would otherwise change torque, line speed and controller mapping as line
builds up. It also makes the storage-capacity calculation independently
replaceable when exact dimensions arrive.

## Benchmarks and main-use-case results

- Capstan law: the nominal `804.5 N` high-side load has `4.584x` traction
  margin; the `2422.81 N` development load has `1.522x`. A deliberately low
  friction case slips and is rejected.
- Drive boundary: nominal loaded torque is `22.935 N m`; the torque/power
  identity closes to floating-point roundoff.
- Guide: the 45-degree guide result is `620.72 N`; its vector support-reaction
  residual is zero. Guide and capstan diameter-to-cable ratios clear the
  declared development screen.
- Termination: cable, termination and series stiffness are `862069`, `1000000`
  and `462963 N/m`. At the nominal load the termination stretches `0.804 mm`
  and the cable `0.933 mm`.
- Dynamic impedance: the 128-element distributed model differs from the
  continuum by no more than `1.026e-6` through 25 Hz. The accepted reduced
  series law differs from the continuum by `8.867e-11` at 10 Hz.
- Slack pickup: the detailed wave model exposes a `637.7 N` transient peak,
  then settles to `555.55 N` versus `555.56 N` reduced. Its work/energy/
  dissipation residual is `7.668e-5` relative.
- Storage: the explicit helix holds `39.592 m`; its capacity differs from the
  reduced layer law by `0.0213%`. At 25 m stored length, active radius is
  `57.5 mm` and fleet angle `0.764 degrees`. The eight-metre payout energy
  ledger closes exactly at displayed precision.
- Supported retrieval comparison: the reduced flexible boundary completes the
  inherited 0.50 m command at `0.4970 m`, with `803.2 N` peak line tension and
  `24.24 A` peak phase current. Wall support remains active, ground support
  stays zero, no receiver releases, and both brakes finish applied.

## Verification campaign

The focused suite covers closed-form capstan, guide-vector and series-spring
identities; zero-friction and low-friction boundaries; geometry mutation;
helical/reduced storage equivalence; fleet angle and payout energy; frequency
and mesh sweeps; zero-to-taut pickup; detailed/reduced agreement; supported
motion; six sensitivity cases; invalid/nonfinite inputs; dependency freshness;
artifact hashes; tamper detection; and failed-gate refusal to seal.

The first focused run correctly exposed two brittle exact-zero assertions at
`2.84e-14 W` and `2.12e-22 m/N`. They were changed to much tighter-than-gate
floating-point tolerances; no equation or outcome was altered. The rerun passed
`35/35` in `30.925 s`.

On 2026-08-25, the complete repository regression passed `450/450` tests in
`1088.178 s`, with no skip or failure.

## Sources used for governing relationships

- MIT OpenCourseWare, capstan-equation lecture:
  `https://ocw.mit.edu/courses/2-007-design-and-manufacturing-i-spring-2009/ecfd249c704b44d30b7d2bb3714a7756_MIT2_007s09_lec18.pdf`
- MIT OpenCourseWare, dynamic capstan amplifier model:
  `https://ocw.mit.edu/courses/2-141-modeling-and-simulation-of-dynamic-systems-fall-2006/09bbd00ad1a816a401f166e35fbaf231_capstan_amplifie.pdf`
- U.S. NIST, wire-rope drum and fleet-angle design discussion:
  `https://www.govinfo.gov/content/pkg/GOVPUB-C13-9d76bc4a2e226b20a3ed34bbe854235b/pdf/GOVPUB-C13-9d76bc4a2e226b20a3ed34bbe854235b.pdf`
- U.S. OSHA rulemaking discussion containing smooth/grooved-drum fleet-angle
  ranges:
  `https://www.osha.gov/laws-regs/federalregister/2010-04-28`

These sources support the equation forms and development screens. They do not
validate the provisional coefficient values or the proposed system.

## Explicit model boundary

The Stage 10A distributed model is used for impedance and slack-pickup
benchmarks. Its nodes are **not** inserted into the inherited 26-state moving
body integrator. The moving comparison uses the separately validated
low-frequency series reduction. Therefore Stage 10 does not yet represent a
single continuous launch-to-capture-to-retrieval event.

Still absent are measured wet/dirty/worn capstan maps, termination hysteresis,
creep and fatigue, guide bearing/keeper dynamics, groove escape, rope wear,
cross-layer crushing, random winding/fouling, level-wind faults, and measured
cable data. These are not hidden by the passing checkpoint.

## Next checkpoint

Stage A6 now refines the parallel attachment track with target uncertainty,
rate-dependent contact, wall-layer response, keeper closure and retention. It
must join the main track before the Stage 11 fault campaign.
