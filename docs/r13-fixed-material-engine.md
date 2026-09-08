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
