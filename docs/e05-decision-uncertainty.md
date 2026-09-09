# E05 — decision uncertainty checkpoint

Seven deterministic cases were run with freshly prepared equilibrium, one
unchanged controller, the corrected E04 split inertia/brake topology, and
0.5 ms timestep. The ranges are **provisional stress/sensitivity points**, not
measured confidence intervals, probability distributions or a global worst-case
proof. The design reference remains a 120 kg person plus 40 kg carried equipment.

Evidence: `simulation/results/e05-uncertainty/summary.json` and per-case 3D
records. Acceptance: `simulation/results/e05-audit-v2/summary.json`.
Audit tests: `simulation/results/e05-audit-tests/` (5 pass). The campaign's
nonzero exit is expected because the low-friction case reaches an unmodeled
slip boundary; it is not relabeled a completed trajectory.

| Change from reference | Observed result | Decision |
|---|---|---|
| None | 0.4970 m rise, 60.56 mm overshoot, 803.20 N peak | Passes the existing short-ascent gates |
| Person 90 kg; equipment still 40 kg | 0.49567 m rise, 68.15 mm overshoot, 651.01 N peak | Fails final-position and overshoot gates; lower load does not mean unchanged controller quality |
| Equipment 20 kg; person still 120 kg | 65.25 mm overshoot, 701.34 N peak | Fails overshoot gate |
| Cable EA halved to 1.25 MN | 62.29 mm overshoot, 802.22 N peak | Fails overshoot gate; compliance matters near the present tolerance |
| Friction 0.08 plus moving power loss | Traction boundary reached at tick 5303, about 2.6515 s | No accepted post-slip prediction; friction margin is not established |
| Brake input-equivalent setting reduced to 2 Nm plus power loss | Eventually holds, but descends 226.0 mm after fault; interface error 0.0455 J | Fails inherited 150 mm descent bound and numerical gate; refinement remains necessary |
| Local disconnect brake response extended from 30 to 100 ms | About 1203.8 N peak; retains support and reaches fault hold | Passes the declared bounded fault/numerical checks; not a measured worst-case brake qualification |

The lighter-mass and soft-line cases have passing numerical energy gates.
Their control-performance failures must not be described as solver failures.
Conversely, the weak-brake load and descent values are diagnostic until refined;
the large descent is already a clear reason not to approve that candidate.

## Independent audit correction

The first new audit checked retained support and final brake hold, but omitted
the inherited `maximum_fault_descent = 0.15 m` condition. Added it explicitly,
along with no ground use and terminal speed at most 0.05 m/s, and added a test
showing that a brake-held state with excessive descent fails. These limits were
already in the supported model; they are not newly selected safety margins.
Earlier audit reports are retained, superseded by v2.

For an interrupted validity-boundary run, false acceptance gates mean “not
demonstrated”; they do not establish that each corresponding physical failure
actually occurred. Read the explicit failure field and last recorded state.

## What now matters most

1. Tune or schedule the controller over mass/compliance, rather than treating
   the nominal tuning as universal. Test geometry-aware tension allocation for
   the asymmetric mounting failure from E04.
2. Verify the actual friction envelope, tail-tension mechanism, brake curve and
   retained inertia. These are design uncertainties, not numbers that more
   timestep refinement can discover.
3. Refine the asymmetric and weak-brake cases before trusting their peak loads.
4. Extend the campaign to combinations, longer motion, battery extremes,
   endurance and other attachment geometries after the short supported model
   is stable. Seven points do not close those requirements.

No design has been certified robust across all 120 kg-person configurations.
No empirical data, complete mass/cost budget, or continuous launch-to-retrieval
qualification is claimed by this checkpoint.
