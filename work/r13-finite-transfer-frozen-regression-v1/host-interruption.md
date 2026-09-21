# Host interruption observed during the regression

Read-only Windows System event-log inspection on 21 September 2026 found a
Microsoft-Windows-Power-Troubleshooter event 1 with:

- Sleep Time: 2026-09-21T10:07:46.665989400Z
- Wake Time: 2026-09-21T10:19:24.412056000Z
- Wake Source: Power Button

This is approximately 697.746 seconds in a low-power state. The tool call
requesting a 50-second test wait returned after about 696.9 seconds. The
in-progress test log reports an error in
`scripts.test_directional_drive_candidate.DirectionalDriveTests.test_short_axial_interval`.
The solver involved has a 90-second elapsed-time budget. The final traceback
and an unchanged-source isolated replay are required before interpretation.

This observation does not convert the full run into a pass. No power setting,
solver budget, tolerance or tested source was changed in response.
