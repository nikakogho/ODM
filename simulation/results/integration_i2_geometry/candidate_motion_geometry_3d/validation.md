# I2-2A validation record

Run on 2026-08-23 from `C:\Users\nikak\source\repos\ODM`.

```powershell
python simulation/scripts/run_integration_i2_geometry.py --run-id candidate_motion_geometry_3d
python -m unittest simulation.tests.test_integration_i2_motion_geometry_3d -v
python -m unittest discover -s simulation/tests -v
```

- Canonical I2-2A run: PASS, 15/15 declared development checks.
- Focused I2-2A suite: PASS, 17/17 tests in 13.808 s.
- Full repository suite: PASS, 269/269 tests in 1880.540 s.
- Browser verification: path buttons and approach/ascent range interaction
  checked at 736 px and 360 px viewport widths; no console warning/error and no
  horizontal overflow.
- Motion authorized: NO.
- Support release authorized: NO.

The full-suite duration is wall-clock test-run evidence, not simulated time.
This record does not make the candidate hardware-predictive or certify human
use.
