# Unoccupied contact/harness experiment handoff

Start with docs/contact-fixture-lab-brief-2026-10-23.md. The complete experiment specification, geometry, load schedule and acceptance criteria are in docs/contact-fixture-test-plan-2026-10-23.md. The PNG/SVG diagram and numerical force vectors are under work/contact-fixture-v2/.

This is a mechanical-test-facility handoff, not construction certification, a complete wearable design, or permission to lift a person. No physical test has occurred. The facility must engineer the actual fixture and installation before testing. The lab brief has not been sent.

The 66.743 kg equipment mass is a retained loading comparator. The included N10 candidate file is only its mass-source provenance; none of that candidate's hardware is being selected by this experiment.

Reproduce the algebraic screen from the extracted directory with Python, NumPy and Matplotlib (tested versions in manifest.json):

    python -m scripts.contact_fixture_design --output work/reproduction-v1
    python -m unittest scripts.test_contact_fixture_design

The included fixture test module has 8 tests. The retained repository test log records these plus 7 earlier contact-audit tests, 15 total; the earlier audit module and its full simulation dependencies are not bundled. The production environment and historical dynamic simulations are not bundled. Existing output directories are rejected.

Plots and calculations are evidence of a static model, not measurements. Read the limits in the test specification before reusing the results.
