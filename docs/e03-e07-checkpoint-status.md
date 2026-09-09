# E03–E07 checkpoint report — 9 September 2026

## Bottom line

The engineering-first implementation/verification pass has been checkpointed
through E07. The delivered artifact is a useful **reduced supported-motion
review package**, not the final detailed end-to-end simulation. Software tests
pass; several design/control cases deliberately do not. E03's full hardware
selection and the complete E04 integration boundary are not declared closed.

| Checkpoint | Delivered and verified | Commit / report |
|---|---|---|
| E03 | 120-row winding-drum/capstan screen, friction sensitivity, holding/payout comparison; conditional capstan reference | `f2de1bb`; [architecture report](e03-architecture.md) |
| E04 | Split rotor, load-side disconnect brake/interlock, finite inventory/traction checks, six main cases and actual 3D records | `8e909e0`; [integration report](e04-integrated-supported.md) |
| E05 | Seven input/fault variations; independent acceptance audit including the inherited descent bound | `11c36ff`; [uncertainty report](e05-decision-uncertainty.md) |
| E06 | Three fivefold-timestep comparisons and 60 distributed-wave relevance screens | `b39d267`; [fidelity report](e06-decision-relevant-fidelity.md) |
| E07 | Latest-source full regression, moving restart checks, browser-reviewed viewer, run guide and backlog reconciliation | This report's checkpoint commit; [run guide](e07-release-guide.md), [verification notes](e07-verification-notes.md), [remaining work](e07-backlog-reconciliation.md) |

## Strongest results

- **1,288 tests pass**, zero failures/errors/skips; exact discovered-test-ID
  coverage, unchanged source, 394.97 s full regression with four isolated
  worker processes. Evidence: `simulation/results/e07-full-regression-v2/`.
  Current Python/test/script/scenario hashes were checked again against that
  report before the release commit.
- The 120 kg person + 40 kg equipment reference achieves 0.4970 m of a 0.5 m
  command with about 803 N peak line force and 24.23 A peak phase current.
- Correcting retained drivetrain inertia and the local disconnect-brake path
  changes an unacceptable exploratory clutch fault into a numerically checked
  supported stop. Fine-run peak force is 1186.19 N; wall support is retained.
- Moving restarts around a controller boundary reproduce complete snapshots
  exactly, including a partly applied local brake and independent motor speed.
- The viewer loads actual saved body/line geometry, works at a 360 px width,
  supports camera views/playback/scrubbing, and visibly distinguishes numerical
  failure, control failure and an unmodeled traction boundary. It is a normal
  local page, not the previously broken inline visualization.

## Findings that remain failures or uncertainties

1. The present controller overshoots with lighter masses or softer line, and
   asymmetric mounting triggers a body-tilt stop. Refinement confirms these are
   not cured by a smaller timestep.
2. A weak brake still permits about 225 mm fault descent, beyond the existing
   150 mm model limit. Eventual brake hold is not acceptance.
3. Low assumed friction reaches an unmodeled continuous-slip boundary. No
   post-slip trajectory is invented or approved.
4. The final architecture, complete assembly mass/price, manufacturing drawings,
   line routing/changeover and supplier-specific compatibility remain open.
   The brake catalogue establishes plausibility, not a bought/qualified assembly.
5. Launch/capture are not yet continuous with loaded motion; dynamic harness
   straps/pressure, reengagement energy, rotor housing reactions and full
   electrical fault transients are still outside this delivered runtime.
6. Long-line rapid events require additional dynamic fidelity. Low-frequency
   short-line agreement does not validate impacts or launch.
7. The actual motion benchmark is a short, roughly 0.15 m/s ascent, not the
   provisional 0.5 m/s / 16 m architecture duty. Exact hardware data and a final
   performance requirement have not been supplied.

Thus this is a checked engineering tool with explicit counterexamples and
limitations, **not an all-green design or completion of the original R programme**.
The most useful next work is reduced-model control/load allocation, followed
by the real launcher/capture join and harness routing—not more parked capstan
solver development without a demonstrated decision need.

## Validation history is retained

Earlier exporter errors, failed numerical cases, the superseded audit, and an
intentionally interrupted sequential full regression remain documented in the
repository. The replacement full regression includes the corrected descent
audit. None of the interrupted or diagnostic-only runs is represented as a pass.

No purchases, vendor messages, physical tests, fabrication or human-use
authorization were performed or implied.
