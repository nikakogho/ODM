# Browser QA, 29 September 2026

Inspected the actual exported page through the in-app browser at
http://127.0.0.1:8951/replay.html. No physics was run by the page.

- Initial frame: preload/brake held, zero travel/speed/current, 8.0000 m material.
- Final frame: 16.000 s, brake-only hold, 0.5057 m travel, -0.0014 m/s speed,
  1619.7 N tension, 7.4975 m material, 45.854 kg equipment inventory.
- Screenshot shows person/package boxes, straps, cable and dashed guide rails.
- Detail/whole-line modes and scrubbing were checked; the whole-line view
  includes the receiver (also checked on the retained partial trace).
- The retained failed partial trace visibly states its failure; it does not
  animate beyond its saved endpoint as though completion succeeded.

This is manual browser QA, separate from automated export geometry tests.
Responsive/narrow-screen explorer qualification is not claimed.
