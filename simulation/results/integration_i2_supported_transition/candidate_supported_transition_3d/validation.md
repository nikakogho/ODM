# I2-2B validation record

Validation date: 2026-08-24

## Canonical generation

```powershell
python simulation/scripts/run_integration_i2_supported_transition.py --run-id candidate_supported_transition_3d
```

Result: 16 of 16 scenario acceptance flags are true, the nominal transition
reaches `I2_2B_SUPPORTED_TRANSITION_COMPLETE`, all seven fault injections reach
`I2_2B_FAULT_STOPPED`, and `i2_2b_checkpoint.json` is written and sealed.

## Focused regression

```powershell
python -m unittest simulation.tests.test_integration_i2_supported_transition_3d -v
```

Result: 12 tests passed in 15.652 s in the final post-documentation audit.

The focused suite covers canonical provenance and hashes, exact checkpoint
import, derivative continuity, receiver-constraint closure, unilateral wall
contact, approach speed caps, short-run cable/momentum/energy closure, nominal
completion, the seven-fault coordinated-stop matrix, timestep refinement and
sealed-checkpoint integrity.

## Full repository regression

```powershell
python -m unittest discover -s simulation/tests -p "test_*.py"
```

Result:

```text
----------------------------------------------------------------------
Ran 281 tests in 1526.769s

OK
FULL_SUITE_EXIT_CODE=0
FULL_SUITE_ELAPSED_S=1527.889
```

No traceback, warning, skip notice or unexpected diagnostic appeared in the
uninterrupted run.

## Interpretation

This validates I2-2B as a reproducible simulation-development checkpoint and
shows that it does not regress the earlier simulation stages. It does not make
the model hardware-predictive, authorize support release or ascent, or replace
the missing measured component, harness, contact, structure and distributed
cable data listed in `docs/integration-gate-i2-2b.md`.
