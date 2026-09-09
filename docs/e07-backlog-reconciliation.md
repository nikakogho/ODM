# E07 — what the remaining R work now means

The E-series delivers an engineering review path for the reduced supported
model. It does not silently complete the original R01–R40 programme.
Historical component passes retain their historical scope. In particular,
R13.03/.04 remain parked/unpassed; no new friction solver is made a prerequisite
for ordinary control, configuration or viewer work.

| Original work | What the active E model uses | What is still open |
|---|---|---|
| R01–R05 cable/guide/storage components | Endpoint elastic/termination law, capstan transport, finite inventory | Moving distributed guide/storage chain and its complete energy/mass interface |
| R06–R08 drive/electrical components | Split rotor on disconnect, local brake, current/thermal accounting and explicit electrical limits | Reengagement/slip work, rotor housing reactions, DC-bus disconnection/dump response, gearbox-break load path |
| R09–R13 distributed cable and seal | Reduced cable plus independent wave-relevance screen | Rapid/long-line dynamics and a verified joined higher-fidelity chain where the screen says it matters |
| R14–R16 launcher/capture/failure | Retained receiver/projectile states in supported mode; older launcher track stays separate | Actual flight/payout feedback and continuous capture-to-loaded-motion join |
| R17–R18 environment/structure | Retained wall and body constraint reactions | General collisions, mount/receiver/substrate compliance and structural qualification |
| R19–R21 body/harness | Editable two-body masses/inertias/joint offsets and mounting eyes | More detailed segments if needed, actual straps/contact/pressure and fit trade study |
| R22–R24 command/sensors/control | Existing short-ascent controller, selected fault injection and stop supervision | Full hand-command lifecycle, sensor/common-mode campaign, geometry-aware tension allocation and mass/compliance tuning |
| R25–R29 end-to-end verification | Bounded supported cases, fault/uncertainty/refinement and restart checks | One- and two-line uninterrupted deployment/capture/retrieval, compounds, endurance and full integration seal |
| R30 inputs/provenance | Strict editable schema for the active reduction | Complete schema for every future mechanism and missing physical data |
| R31–R32 manufacturability/optimization | Winding/capstan envelope screen and published brake plausibility reference | Full drawings, component compatibility, mass/cost/thermal budget, actual market/manufacturing confirmation and optimization |
| R33 measurement protocol | Existing import-contract work plus explicit E07 measurement requests | Complete component/system calibration and held-out validation protocol; not declared complete here |
| R34–R36 empirical validation | No invented measurements | Qualified real data, calibration/identifiability and held-out discrepancy assessment |
| R37–R39 viewer/explorer/release | Actual supported-state 3D replay, CLI regeneration, tests and run guide | Full mechanism rendering, interactive solver-backed parameter editor, clean-machine packaging |
| R40 final acceptance | Explicit reduced-model validity boundary | Complete integrated and empirical acceptance |

## Next useful engineering sequence

1. **R24-reduced:** geometry-aware load allocation and controller tuning across
   the demonstrated mass/compliance cases. Do not hide failed performance by
   changing the acceptance thresholds or replacing body motion with a prescribed path.
2. **R14/R15-reduced join:** connect the existing launcher/capture track to the
   supported state contract without a fresh equilibrium or energy reset. Resolve
   the physical line routing/storage changeover before claiming this join.
3. **R20/R21-reduced:** introduce actual harness routing/compliance and compare
   pickup positions, using measured or explicitly provisional parameters.
4. Extend **R27/R28** compound faults, battery/endurance and long-line cases.
   Add distributed dynamics where the E06 regime screen or measured discrepancy
   justifies it, rather than reopening the parked detailed capstan programme wholesale.
5. Complete **R30–R33** provenance, drawings, whole-design feasibility and the
   measurement/validation contract. Real-data gates remain external where the
   required evidence is unavailable.

These are work priorities, not new numbered replacements for the user's R IDs.
The software can proceed with provisional inputs; physical feasibility and
empirical accuracy cannot be inferred solely from passing software tests.
