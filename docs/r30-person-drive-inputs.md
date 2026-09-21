# R30 editable inputs for the rotating person/drive branch

`scripts/person_drive_inputs.py` serializes the complete current model: drum
and cable geometry, carrier mass/inertia and attachment offset, electrical and
gear parameters, articulated segments and joints, straps, routed straps,
contacts and joint cones. All fields are explicit, in SI units and radians,
with per-section assumed/published/measured provenance. Missing/unknown fields,
duplicate JSON keys, nonfinite values and inconsistent gravity are rejected.

`work/r30-person-input-roundtrip-v1` passes six checks and four tests. Parsing
the exported reference preserves the entire model, instantaneous derivative and
energy exactly. Moving one equipment-side strap attachment by 100 mm changes
the actual person generalized force; the geometry is not merely visual metadata.
The offset variant is a fresh diagnostic, not an equilibrium or approved fit.

The exported `model.json` and `initial-condition.json` are provisional complete
inputs, not a resumable checkpoint. Changing dimensions starts a new scenario;
it cannot silently reinterpret stored cable length, strain, angular momentum,
preload or an old energy reference. The controlled-motion fixture still has
its declared centered/vertical restrictions. A general scenario editor and
arbitrary-input trajectory qualification remain open; this does not close R30
or claim that measured hardware properties have been supplied.
