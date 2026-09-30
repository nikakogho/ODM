# N10D.2c continuous supported bench — corrected scoped checkpoint

The corrected v3 normal and blocked-exhaust cases both complete, and each passes
its normal/refined **dense-v1** comparison. See the [prospective correction and
comparison protocol](n10-capacity-recovery-protocol.md). The failures below stay
retained; neither the v1 mode defect nor the v2 raw-onset-force comparison is
retroactively passed.

The corrected normal case recaptures the drum at 0.070032048 s after detecting
capacity restoration at 0.068098852 s. Final payout is 9.1894 mm. The payload
still oscillates (final velocity -0.08090 m/s); holding the drum is not settling
the payload. With blocked exhaust the payload travels 456.48 mm downward and
is still descending at 2.96805 m/s at 0.35 s. Brake capacity is only 5.161 Nm.
This is a **device-failure outcome** despite a successful numerical solve.

Normal/refined runs take 173.314/251.992 s; blocked/refined take
191.106/290.214 s. All retain unchanged source manifests and 351 physical
common-clock samples. Maximum paired payload-speed discrepancy is 4.91e-8 m/s
normal and 1.75e-7 m/s blocked; event discrepancy is below 5.07 ns. Pointwise
force exactly at a discontinuous contact-onset root is explicitly not claimed;
post-contact brackets and all common-clock forces pass unchanged force limits.

The `work/n10-capacity-recovery-tests-v2` receipt has 56 focused passing checks,
no failures/errors/skips, 92.549 s. It includes the first independent valve-lag
primitive tests, but **not** a common-runtime valve/pilot-power integration.
The figure [motion and braking](../work/n10-supported-pneumatic-figure-v3/motion-and-braking.png)
uses these saved v3 states and was visually inspected. Nothing here closes N09,
moving-carrier coupling, the remaining N10 duties/faults, or physical validation.

## Historical failures and their evidence

**Do not treat the v1 continuous traces as qualified physical trajectories.**
They exposed a missing capacity-recovery event described below. Numerical
refinement agreement does not repair that mode-logic error.

This fixture is a fixed winch with an actual 120 kg **point payload**, one
compliant cable cell and the aggregate pneumatic plant. It is not the 55.214 kg
wearable swivel assembly: it deliberately retains the small reference drum
(0.03 m core, 0.0006 kg m2 inertia), 16:1 gearbox and fixed carrier. The body's
gravity direction is called +X/down in this bench. The piston axis is transverse
to gravity. Motor phases are isolated and the output clutch remains open.

The sequence requests pneumatic release for 60 ms, then removes release-control
power and continues through 350 ms. Two pressure-equivalent calipers share one
finite reservoir. No valve delay/pilot-power model, wear evolution or product
release calibration is claimed. Backlash, added shaft/traverse loss and nine
thermal stores are present, with explicit provisional parameters.

## Event handling

Actual pressure/temperature-dependent capacity selects the modes. At detected
capacity loss, `n10_capacity_events.py` retains the old constraint for a reported
10 ns right-hand bracket, advances all physical states, and then reselects using
the right-hand state. At zero slip it uses the existing physical impulse and
projection-work ledger before reselection. Neither join resets pressure, current
or heat. The stricter case uses a 5 ns bracket as well as tighter integration.
These are bounded approximations requiring comparison, not exact event proofs.

Three focused event tests pass. The source-bound
`work/n10-legacy-event-tests-v1` receipt passes ten checks including the older
supported mechanical solver/heat/restart path, with no failures or skips.

## First continuous result

`work/n10-supported-pneumatic-v1` completed in 192.060 s with unchanged sources.
Four port transitions occurred: capacity loss at 0.038062918 s, brief recapture
at 0.048757817 s, renewed slip at 0.049162491 s, final drum recapture at
0.070819348 s. Those events are retained; they are not simplified into one stop.
At 350 ms the drum has paid out 9.4486 mm and recorded 2.8141 J brake slip heat.
Maximum saved-frame energy discrepancy is 6.72e-7 J against the preregistered
1e-5 J global gate.

The payload is **not settled**: its velocity is -0.10354 m/s (upward in this
coordinate convention) at the final frame. This bench currently has an elastic
cable without strain damping. Drum holding and payload settling are distinct
outcomes. A convergence pass would not establish a safe or satisfactory stop.

The tighter run completed in 265.068 s. Its saved-state comparison passes the
declared numerical limits (event difference 4.85 ns, payload position 7.44e-10 m,
velocity 4.90e-8 m/s). This is not a dense continuous or spatial comparison.

The blocked-exhaust case accepted a prefix through 0.31 s, then exhausted its
120 s interval budget at a later internal trial. Its last accepted payload
speed is 2.5943 m/s downward and displacement is 0.34517 m. The later trial is
not accepted and the full 0.35 s fault case fails.

## Defect discovered in the dynamic-capacity join

Mode `2` means no available friction capacity at selection time. A caliper that
starts an interval without pad contact can regain contact as pressure and
temperature evolve. The existing selected-mode friction function continued to
apply zero brake force for that entire interval; end-mode checks did not reject
the mismatch. In the normal case the mode was `2` at 0.06 s and still `2` at
0.07 s despite approximately 11.23 Nm of restored capacity.

Both refined normal runs share this error. Their agreement and good energy
balance cannot validate a missing physical force. The primitive pneumatic
mass/energy tests, fixed holding/released-state checks and static thermal tests
retain their narrower meanings; continuous capacity recovery does not pass.

Required fix: detect the onset of positive contact/thermal capacity while a
port is open, bracket it on the common clock, and reselect before subsequent
motion. Include both moving and zero-slip cases. Rerun normal, refined and fault
cases, retaining these source-bound failures. Spatial/full-route qualification
still remains in N09 and is not superseded by this bench.
