# Report-writing failure, not a sealed campaign

The first retrieval solve reached its final 3 s checkpoint. Its final report
then failed JSON serialization because `complete_samples` was a NumPy Boolean
when the common-time grid was complete. Earlier incomplete runs short-circuited
that expression to a native false value, so they did not expose the bug.

All phase checkpoints including `retrieve/final.json` remain intact. No
`summary.json` or full saved observation history exists for this attempt;
there is no qualified normal/refined comparison and the remaining campaign
cases were not run. Do not invent or reconstruct the lost history from the
sparse phase checkpoints.

Correction: independently tested native-Boolean complete-grid validation,
including missing/nonfinite timestamp cases, plus incremental observation
saves during every fresh run. Repeat the campaign into a new output directory.
