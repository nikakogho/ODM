# E07 additional verification record

## Moving-state restart checks

Executed on the frozen E04 physics source before the final reporting-audit
change (the audit change does not alter runtime equations). Prepared the
supported reference, advanced to tick 4999 at 0.5 ms, and branched mechanical
disconnects at ticks 4999, 5000 and 5001: immediately before/on/after the
2.5 s controller boundary. Each branch advanced 20 ticks into local brake
application, round-tripped its complete snapshot through JSON, then compared
100 additional ticks with its uninterrupted counterpart.

All three complete snapshots matched **exactly**, including physical state,
free motor speed, disconnected elapsed time, controller memory and ledgers.
At the comparison endpoint, local elapsed disconnect time was 0.060 s;
free motor speeds were 54.044906, 54.065180 and 54.085186 rad/s respectively.
The largest body energy residual across the branches was 0.00044345 J and
the largest interface mismatch was 0.00388605 J. These are bounded restart
checks, not complete restarted trajectories to final hold.

The reusable unit tests additionally cover connected equivalence, connected
and disconnected restarts, source/input-bound snapshot validation, changed
brake response, tampering, passivity and unsupported reengagement.

## Browser review

Used an actual Chrome tab against the local HTTP server. The Codex in-app
browser initially timed out; it was not treated as successful visual review.

Observed and checked:

- Nominal 526-frame dataset loads; no invented animation or external CDN is used.
- Scrubbing to frame 250 gives 5.00 s, ASCENT, 0.421 m rise, about 0.150 m/s,
  797.2 N each line, 22.9 A each motor and 2.956 m paid length.
- Front/side/orbit views use the same recorded coordinates. Fixed overlapping
  left/right receiver labels in side view by placing labels on opposite sides.
- At 2.60 s in the corrected clutch case, the left clutch is OPEN with local
  brake capacity about 144.3 Nm while the central brake request is still 0%. Renamed the
  central request label so these are not presented as contradictory states.
- Playback advances actual recorded frames and changes Play to Pause. This
  check also caught mixed legacy diagnostic semantics: the connected-axis
  `brake_torque` diagnostic is signed torque, while the free-axis value is
  available capacity. The viewer now shows explicitly labeled **capacity**,
  deriving the central value from the declared rating/request; it does not
  present that mixed diagnostic as measured/applied reaction torque.
- A 360 px viewport stacks controls and the selected-state panel without
  horizontal overflow; the 3D scene and receiver labels remain legible. Restored
  normal viewport after testing. Dark theme is coded but not visually verified.
- The 90 kg-person case visibly warns that motion finished but position/overshoot
  targets failed. Low friction visibly reports the unmodeled traction boundary.
- An explicitly nonexistent campaign produces a 404/no-data message with no
  stale frame, statistics or inputs left on screen.

The viewer is a local replay/review interface. No browser-side physics solver,
measured anatomical surface, moving harness straps or pressure visualization is
claimed. Python geometry-export tests bind displayed data to actual world state.
