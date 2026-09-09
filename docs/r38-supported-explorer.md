# R38 enabling checkpoint — solver-backed supported-model editor

Status: working reduced-model explorer, not completion of the full-mechanism
R38 scope. It edits the strict E02 configuration and runs the R24 supported
controller, then loads actual saved results into the existing 3D viewer.
It does not simulate launcher/harness mechanisms missing from that model.

```powershell
.venv-reports/Scripts/python.exe -m simulation.src.odm_sim.r38_explorer --port 8767
```

Open [the local editor](http://127.0.0.1:8767/). The server must remain running.
It binds only to 127.0.0.1. No external service or hardware is contacted. Edit
the JSON dimensions/parts, then choose **Recompute physics**. Camera controls
remain presentation-only. The old result stays visible until calculation ends;
the status explicitly distinguishes pending, rejected, failed and accepted
reduced-model outcomes. Restoring inputs does not claim to recompute physics.

## Boundaries and verification

- 28 dependency-focused tests passed: request schema, invalid numbers, duplicate
  keys, size limit, concurrent-job rejection, worker error retention, owned
  input snapshots, Host/Origin/session-token checks, restricted static paths,
  E02 parameter validation and independent outcome audit. Exact coverage and
  unchanged source: `simulation/results/r38-explorer-tests-v1/`.
- One calculation at a time, at most 20 jobs per server session, random owned
  output directories and overwrite refusal. No user-supplied command or path
  is executed. The calculation remains subject to the E04 case time budget.
- Browser test changed person mass from 120 to 90 kg and executed the real
  solver. The result passes the unchanged reduced gates and displays 470
  recorded frames, about 645 N initial tension per side rather than nominal
  794 N. Saved successful flow: `explore-cfe7501e1541bcc3`.
- Browser checking caught a broken relative iframe URL when opening `/`;
  corrected both initial and result routes to `/viewer/e-series.html`.
- Invalid input produced the visible schema error without a simulation run.
  Playback advanced actual time and reached the Replay state at 9.37 s.
- At a 360 px viewport, actual document width and scroll width both measured
  345 px (scrollbar excluded); controls stack without horizontal overflow.
  Normal viewport was restored. The recorded 3D view was visually inspected.
- Browser selector timeouts were recovered with a fresh DOM observation and
  the input's explicit ID. A timed-out Pause action at the terminal frame was
  resolved by observing Replay, not blindly clicking again.

The editor currently exposes the existing JSON schema, not a complete
dimension-aware CAD interface. Controller gains, full launch/storage/harness
configuration, scenario comparison and complete duty choices remain open.
No finished R37/R38/full R39 acceptance is implied.
