# Cross-configuration evidence audit — enabling work, not R33 completion

R13 is still open. This computer-side tool closes one previously documented
import gap while numerical campaigns run; it does not skip R14–R32 or complete
the eventual R33 measurement protocol. No measurements have been acquired and
no fitting, physical testing or hardware action is requested here.

The existing single-configuration importer cannot by itself detect a held-out
experiment reused for calibration under a different configuration. The new
campaign importer audits all declared groups together and retains exact bytes
of each record and configuration. A version-1 catalogue has this shape:

```json
{
  "schema_version": 1,
  "entries": [
    {"record": "records/run-a.json", "configuration": "configurations/design-a.json"},
    {"record": "records/run-b.json", "configuration": "configurations/design-b.json"}
  ]
}
```

Paths are relative to the catalogue folder. Parent traversal, absolute paths,
ambiguous components and resolved paths outside that folder are rejected.
Each record must match its configuration hash and pass the strict record
schema. Repeated record identities/content and cross-partition experiment
group leakage are rejected even across configurations. Unknown/duplicate
catalogue keys and changed input bytes fail closed. Outputs cannot overwrite
an existing directory.

```powershell
.venv-reports/Scripts/python.exe simulation/scripts/inspect_measurement_campaign.py --catalogue campaign.json --output campaign-inspection
```

The format only checks declared identities and partitions. It does not prove
honest metadata, independence, authenticity, clock calibration or scientific
validity. Synthetic records remain diagnostic-only. Configuration bytes are
bound, but their physical schema still belongs to the separate parameter
contract. The report deliberately counts *declared* physical held-out records,
not validated evidence.

Thirteen focused tests pass: the seven existing record tests and six campaign
tests, including cross-configuration leakage, configuration mutation, exact
snapshots, path boundaries, strict schema and overwrite refusal. These test
fixtures are synthetic parser exercises, including the deliberately
mislabelled records used to test rejection; none are physical observations.

The full R33 work still needs procedures and sampling/uncertainty budgets for
every integrated mechanism, preregistered acceptance criteria, executable
discrepancy/identifiability analyses and a complete evidence inventory tied to
the ultimately qualified model. R34–R36 still require real applicable data.
