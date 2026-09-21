# Browser QA receipt — 2026-09-21

Artifact: `replay.html`
SHA256: `aba7c47b8cedd29a64aad4539597484ea7a7adec4d0840d140fc5a2f28aaecae`

Observed in the Codex in-app browser using the local read-only preview.

- Final V4 scrub: frame 203/203, 1.750 s, isolated brake-only hold, root rise
  30.006 mm, person speed 0.871 mm/s, equipment speed 0.087 mm/s.
- V4 playback restarted from the final frame, visibly advanced through powered
  rise, and completed at 1.750 s with the Replay button.
- V4 Front control set orbit/elevation to zero without changing final data.
  Side/orbit behaviour was also checked in V3 before the caption-only change.
- Desktop dark-mode rendering inspected. At 390 px the control rows/legend
  wrapped without horizontal overflow. At 320 px the V3 canvas caption clipped;
  V4's two-line caption was visually rechecked and fits.
- Final normal viewport restored: inner width 1280 px, document scroll width
  1265 px. No error text or captured browser error/warning logs.

This is an observed UI check, not a automated cross-browser suite or physics
validation. The HTML embeds its data and needs no external assets. The local
preview server is optional; the standalone file remains usable in a browser.
