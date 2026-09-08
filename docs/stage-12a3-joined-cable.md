# Stage 12A-3: restartable finite feed/active-span coupling

## What now evolves together

Two finite, straight, taut elastic cable spans now share a moving material
interface. Both spans evolve strain, material velocity and geometry using
the previous ALE core. The same Riemann interface state supplies the flux
leaving one span and entering the other. Unlike the earlier immutable
inventory partition, the feed-side state actually evolves mechanically.

The total reference length is finite and fixed. Moving the internal cut
reclassifies cable between feed and active spans. It does not add material
at an external boundary. Neither span may be exhausted: the scheduled cut
must remain strictly within the finite inventory. Invalid requests fail
without modifying the immutable run state.

**This is not a wound reel model.** The feed is another straight taut cable
span, and the moving interface is not a stationary physical guide or capstan.
No spool radius, rotational inertia, winding curvature, slip or brake power
has been added. The old `MaterialBook` is not silently reused as a second
owner of the same mass or energy. This is the mechanically evolving limiting
case needed before a different feed/storage boundary is introduced.

## Interface checks

The coupling computes both span updates from their old states, not by updating
one span before evaluating the other. Therefore both see the same old-time
interface data and the same material face speed. Per-span energy and momentum
fluxes cancel internally. Independent exterior-face fluxes are used for the
global ledger; the code does not assume the cancellation merely because both
spans have a ledger.

Physical join continuity is checked from the separately reconstructed position
on each side. The join is not welded by overwriting one result with the other.
At a stationary join, equal-size subgrids reproduce the single-grid strain
and velocity arrays **exactly** after 100 steps in the focused comparison.

## Restart contract

The run owns material properties, fixed timestep, complete material-cut
schedule, integer tick, both full cable states, initial inventories, cumulative
boundary inputs, numerical energy defect and maximum residual diagnostics.
Save/resume includes all of them; no Python callback is omitted from a snapshot.

Snapshots carry a strict schema version, canonical payload checksum and hashes
of all simulator Python modules. Changed sources, corrupt payloads, unknown
schema fields, invalid domains and incompatible ticks are rejected. Adding a
module changes source compatibility; reproduce old snapshots at their original
revision rather than editing old hashes. The checksum detects corruption; it
does not authenticate an untrusted party or validate hardware.

## Campaign results

The toy cable has total reference length 1 m, mass 0.2 kg, EA=100 N and mean
strain 3%. A 1 mm sine displacement starts a standing wave between fixed
physical outer ends. The internal material cut completes a smooth reversal
cycle over 0.04 s, moving between 0.46 and 0.54 reference metres.

| Cells per span | Steps | Maximum exact-wave position error | Numerical energy loss |
|---:|---:|---:|---:|
| 16 | 400 | 114.63 micrometres | 55.75 microjoules |
| 32 | 800 | 58.89 micrometres | 29.70 microjoules |
| 64 | 1600 | 29.84 micrometres | 15.33 microjoules |
| 128 | 3200 | 15.02 micrometres | 7.79 microjoules |

All eight campaign gates pass. Across the refinements, 160 JSON restarts
reproduce the uninterrupted state exactly at every subsequent comparison.
Maximum join gap is below 1.56e-15 m, momentum residual below 2.69e-17 N s,
and measured interface power mismatch is zero in these runs. The final
position error is below the frozen 30 micrometre bound. Source hashes remain
unchanged throughout the campaign.

Numerical energy loss is still visible. Refinement reduces it; it is not
assigned to physical rope damping or silently removed from the residual.
The prescribed interface motion is a numerical test driver, not proof that
a real motor, guide or storage system can achieve that motion.

![Finite-span exchange and refinement](../simulation/results/stage_12a3/joined/finite-span-coupling.png)

Nine focused tests cover both-span motion/conservation, every-tick restarts,
corrupt/incompatible snapshots, finite-span exhaustion, atomic CFL failure,
schedule completion, visible energy loss and stationary-join single-grid
equivalence. Full regression evidence is saved separately under
`simulation/results/stage_12a3/joined_verification/`.

Full regression: **756 tests passed** in 393.7 seconds, zero failures/errors/
skips, exact test-ID coverage and unchanged source files during execution.
The campaign was repeated with identical numerical results. The saved figure
was rendered from those results and visually checked before commit.

## Remaining work

Next coupling work must introduce an actual feed/guide boundary with mechanical
constraints and work/reaction accounting, not rename this straight span a
spool. Slack handling, 3D bending/contact, finite reel inertia and drive/brake
feedback remain unimplemented in this solver. No person timeline is enabled,
and this remains numerical verification with toy data, not hardware validation.

## Reproduction

```powershell
python -m unittest simulation.tests.test_stage12a3_joined_cable -v
python simulation/scripts/run_stage12a3_joined.py
.venv-reports/Scripts/python.exe simulation/scripts/render_stage12a3_joined.py
python simulation/scripts/run_parallel_regression.py --output simulation/results/stage_12a3/joined_verification --workers 4
```
