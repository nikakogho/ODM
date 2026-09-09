# Isolated development-integrator experiment

This is not an accepted runtime dependency. Release 3.12.0 remains pinned in
`.venv-contact`; the custom simulator remains in `.venv-reports`.

Upstream: https://github.com/google-deepmind/mujoco

Exact source revision: `297f5fc6592e89fc41960251e88b6cf94fd7573e`.
Version label in that tree: development `3.13.0`, not a released-version claim.
Its `discrete` integrator includes position stiffness; the released integrators
do not. Stability beyond the explicit wave timestep is not an accuracy claim.

## Local build recipe

1. Clone into ignored `.experimental/mujoco`, verify the exact revision above.
2. Use Visual Studio 18 2026 BuildTools, MSVC 19.51.36248.0, Windows SDK
   10.0.26100.0 and its bundled CMake 4.3.
3. Configure with `cmake -S .experimental/mujoco -B .experimental/mujoco-build
   -G "Visual Studio 18 2026" -A x64 -DMUJOCO_BUILD_TESTS=OFF
   -DMUJOCO_BUILD_EXAMPLES=OFF -DMUJOCO_BUILD_SIMULATE=OFF
   -DCMAKE_INSTALL_PREFIX=<absolute workspace>/.experimental/mujoco-install`.
4. `cmake --build .experimental/mujoco-build --config Release --parallel 4`,
   then `cmake --install .experimental/mujoco-build --config Release`.
5. Create `.venv-contact-dev` using the same Python 3.14.6 interpreter.
6. With that environment's Scripts directory first in PATH and VIRTUAL_ENV set,
   run the upstream `python/make_sdist.sh` using Git Bash. This installs the
   upstream hash-pinned source-generation dependencies and generates the sdist.
7. Set MUJOCO_PATH to the absolute local install directory, MUJOCO_PLUGIN_PATH
   to `.experimental/mujoco-build/bin/Release`, and CMAKE_GENERATOR to
   `Visual Studio 18 2026`. Put the bundled CMake binary directory on PATH.
   Install the generated `python/dist/mujoco-3.13.0.tar.gz` into the isolated
   environment. Record exact binary hashes and packages using
   `simulation/scripts/record_r13_development_engine.py`.

The native library compiled successfully. Compiler conversion/deprecation
warnings were visible; these are not a passing upstream test suite (that suite
was disabled for this initial build). Required local independent tests follow.

## Observed outcome

Both Python wheel attempts failed. The logged, four-worker retry identifies
`LNK2001`/`LNK1120`: missing copy constructors for the Python wrappers around
`mjVisual`'s anonymous `rgba` and `headlight` structures. This is not evidence
that parallelism caused the first failure. No development Python package was
successfully installed. The build retry log remains under `.experimental`.

A small checked-in native C++ front end compiles and runs against the exact
development DLL, avoiding that unrelated binding failure. It records binary,
DLL and source hashes, initial states and exact restart comparisons. Eighteen
axial probes (endpoint perturbation and lowest axial mode) finish and restart
exactly. The endpoint perturbation's high frequencies are heavily damped;
the lowest-mode energy loss is explicitly reported as numerical, not heat.

Twelve capstan cases compare Newton and CG at three timesteps on two meshes.
Large steps produce effective-metric under-convergence warnings and substantial
nonphysical energy growth. Switching to CG does not cure this. These settings
are rejected, not promoted on the basis of faster runtime or exact restart.
Evidence: `r13-native-discrete-modal`, `r13-native-discrete-low-mode`,
`r13-native-discrete-capstan`, `r13-native-discrete-capstan-cg`.

## Adoption constraints

- Compare resolved RK4 against independently computed finite-EA axial modes.
- Report implicit numerical energy loss separately; never call it physical heat.
- Check exact state restart and topology/mass ownership.
- Re-run contact, holding, multi-turn and refinement cases before integration.
- Do not use no-slip refinement blindly: upstream documents an approximate
  metric that omits tendon coupling in that post-pass.
- Preserve the ability to reproduce the released-engine and custom references.
- Full supported-body/drive/storage integration and R13's other gates still apply.
