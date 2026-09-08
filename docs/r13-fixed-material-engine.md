# R13 alternative numerical route: fixed material, compiled dynamics

Status: **experimental prerequisites only; R13 remains open**. The accepted
custom ALE/body/electrical reference is unchanged. This alternative keeps every
rope material node present instead of transferring mass through moving cuts.
It may simplify moving contact, separated wraps and deployment, but those
advantages must be demonstrated, not inferred from an engine's feature list.

## Reproducible isolated environment

Use `.venv-contact/Scripts/python.exe` with
`simulation/requirements-contact-probe.txt`. MuJoCo 3.12.0 and all installed
dependencies are pinned separately from the accepted report environment.
Generated XML, version information, source manifests and runner hashes are
retained with each probe.

The installed 3.12.0 API has Euler, RK4, implicit and implicitfast integrators.
The latter two are implicit in velocity, **not position**. A newer `latest`
documentation page mentions a position-implicit `discrete` method, but it is
absent from the installed/versioned API and is not used. The probes use resolved
RK4. [Versioned computation reference](https://mujoco.readthedocs.io/en/3.12.0/computation/index.html).

Spatial tendons with spring-length interval `[0, reference_length]` supply
tension-only axial elasticity. Edge stiffness is EA/reference_length. Optional
1D flex geometry supplies capsule-segment collision shapes, not additional
elasticity or mass. The inextensible cable plugin is deliberately not being
used as a finite-EA rope. [XML reference](https://mujoco.readthedocs.io/en/3.12.0/XMLreference.html),
[official cable-plugin description](https://github.com/google-deepmind/mujoco/blob/main/plugin/elasticity/README.md).

## Verified prerequisites

- Six stiff axial runs, 16/32/64 cells at two timesteps, compare against an
  independently assembled exact mass/stiffness modal solution. All nine gates
  pass. Fine position errors are below 6e-12 m; fine velocity errors below
  7e-6 m/s. The 64-cell fine run advances 1 ms in about 0.44 s. No contact,
  spool or body is present in that speed measurement.
- Forty randomized 3D chains recover independently calculated central axial
  forces and elastic energy, for EA=1 kN and 2.5 MN. Compressed/slack edges
  produce no compression force.
- A freely moving bent chain preserves linear/angular momentum and energy,
  and restarts exactly with the complete engine integration-state vector.
- Three source-bound schema tests check nonuniform material-mass lumping,
  pinned material ownership, finite-EA constants, invalid inputs and deterministic
  XML. A pinned vertex's half-edge mass is accounted separately from dynamic
  mass; it is not silently assigned to a moving neighbor.

Evidence directories: `r13-fixed-material-engine-probe`,
`r13-fixed-material-spatial-probe`, `r13-fixed-material-schema-tests`.

## Contact is not qualified yet

The initial cable-segment/plane sweep settles to the correct weight and
restarts exactly. Softer frictional contact misses the predefined sliding-speed
bound and can intermittently leave contact. This is not a successful capstan
model. The initial report also hit a NumPy-boolean serialization error; inputs,
all eight trajectory results and a failure note are retained. The follow-up
sweep uses the existing scientific JSON serializer and tests contact-parameter
convergence rather than widening the physical comparison threshold.

MuJoCo emits a compiler warning that the flex itself has no stiffness or
constraint. That is intentional here because separate tendons provide the
elasticity; the warning is retained, not suppressed. Runtime numerical warnings
are checked independently and must remain zero.

The 16-case follow-up sweep confirms the softer 0.9 impedance is ineligible
under the original sliding-speed bound; the overall sweep therefore remains
failed. At 0.9999 impedance and dt=1e-7 s, the speed discrepancy falls to
1.44e-6 m/s. Horizontal impulse agrees with friction coefficient times the
actual normal impulse to about 3e-14 m/s, showing the larger discrepancy is
associated with residual vertical motion, not lost horizontal momentum.
This selects a candidate for further contact refinement; it does not close
static holding, frictional heat/passivity, capstan or long-duration gates.

Remaining adoption gates include friction/contact refinement and passivity,
actual multi-turn routing and material clearance, enough retained inventory,
drive/electrical/body coupling on one clock, state/energy ownership, equivalent
reference limits, supported geometry, failure cases and useful-duration runtime.

## Holding and multi-turn contact investigation (2026-09-09)

Three retained holding probes compare RK4 timestep refinement and implicitfast.
In the two-node below-capacity test, the default soft constraint creeps;
ten no-slip refinement iterations eliminate measured tangential drift. This
is a bounded result, not a general static-friction validation. High-load slide
errors are nonmonotone with timestep and still require normal-impulse and
contact-energy analysis. Evidence: `r13-fixed-material-holding-probe`,
`r13-fixed-material-holding-implicit`, `r13-fixed-material-holding-rk4-fine`.

The first six-turn capstan probe loses much of its contact support. Inspection
of the [versioned engine collision source](https://raw.githubusercontent.com/google-deepmind/mujoco/3.12.0/src/engine/engine_collision_driver.c)
confirms flex contacts are filtered to `mjMAXCONPAIR` per pair. The observed
50-contact saturation therefore cannot be interpreted as physical traction
failure. That original failed/incomplete-model evidence is retained in
`r13-fixed-material-capstan-probe`.

An opt-in `contact_chunk_edges` partitions contact geometry without changing
the physical nodes, their masses, or the tension-only tendons. Each edge occurs
exactly once. Boundary vertices reference the same existing bodies. Contact
masks explicitly disable all cable-cable collisions, including across chunks;
this remains a declared omission, not a self-contact implementation. Four
schema tests pass, including ownership and invalid chunk-size rejection.
Dynamic refinement and contact coverage remain separate acceptance gates.

The nine independent partition checks pass all nine gates. For 6 turns with
64 edges/turn, chunks of 8, 16 and 24 edges each recover all 384 contacts,
versus 50 unpartitioned. There are no duplicate edges or coincident contacts;
body masses, passive elastic forces and energy remain bitwise identical.
Below the cap, edge sets agree. Evidence: `r13-contact-partition-checks-v2`;
the initial strict-scalar fixture error is retained separately.

The chunked dynamic probe finishes five of six cases. Six turns/coarse mesh
at 0.1 ms has 169 active contacts and maximum speed 0.373 m/s, versus 8.31 m/s
with the truncated contact set. The six-turn fine mesh reaches only 7.5 us
before its 45 s computation budget is exceeded (48.6 s between checks).
Therefore restored contact coverage does not solve the runtime gate. The
quarter-turn coarse case also gains 5.49 uJ of mechanical energy minus
external work; contact storage/work has not yet been separated from friction.
Neither useful-duration performance nor passivity is qualified.

Ten-step solver-cost diagnostics vary solver/cone and numerical tolerances;
none establishes the required speedup (roughly 0.14-0.22 s per ten steps).
These cost probes ran alongside the full regression, so they are diagnostic,
not clean hardware benchmarks. No changed setting was adopted. Full regression
passes 1,067 tests with unchanged inputs and exact IDs (324.3 s).

Next experimental route: build upstream commit
`297f5fc6592e89fc41960251e88b6cf94fd7573e` (development 3.13.0), whose source
contains the position-implicit `discrete` integrator absent from release 3.12.0.
The build and Python environment are isolated under `.experimental` and
`.venv-contact-dev`; the accepted runtime and pinned release are untouched.
Successful compilation alone will not qualify this integrator or its damping.
