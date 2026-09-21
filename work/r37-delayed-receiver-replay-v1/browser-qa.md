# Browser verification, 21 September 2026

Inspected the generated local page in the Codex in-app browser at
`http://127.0.0.1:8950/replay.html`. Physics data came from the complete delayed
8-cell chain. Export source paths refer to the isolated mass-properties
checkout; this let the main 16-cell campaign retain its frozen source tree.

- Export: five geometry/phase tests pass; 209 frames, exact joined physical
  boundaries, original time from 0 to 1.78 s.
- Frame index 118 visibly reports 1.540 s and "Brake response delay; zero
  capacity". The next frame reports 1.545 s and "Brake applying; motor still
  powered". No capacity is implied during the free prefix.
- Final index 208 reports isolated brake-only hold, 29.986 mm root rise,
  0.671 mm/s person speed, 0.250 mm/s equipment speed and -0.00001 A current.
- Playback progressed from the delay through guard to the final Replay state.
  Front and Side buttons updated orbit/elevation as expected.
- Desktop and 320 px layouts inspected. The new delay label wraps legibly.
  At 320 px the document scroll width equals client width (320); canvas width
  is 290 px. A full-page screenshot had stitching duplication, so ordinary
  viewport screenshots and DOM counts were checked: one values panel, one
  aside, no actual duplicate content.
- No error/warning browser logs returned. Tested dark appearance only; this
  is not a cross-browser, light-theme or physical-device qualification.
- Temporary viewport override reset afterward. The new tab is retained as
  a deliverable; the standalone HTML also works independently of this server.

The early failed stop criterion and lack of realistic switching, capture,
measured anatomy, pressure and indefinite support remain visible. No physics
was recomputed in the browser and no motion was magnified.
