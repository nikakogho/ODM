# Restartable implicit intervals and command boundaries

The new interval API accepts a complete model and state rather than resetting
the supported-load fixture. It preserves physical heats, current, motor and
gear states, clock, numerical defect, projection work and mode history. Its
source-bound envelope also retains solver controls and the complete command
schedule. Crossing an unprocessed command boundary is rejected.

The present adapter requires a disconnected clutch. It supports static or
slipping brake intervals, not arbitrary internal mode changes. It checks the
selected mode at accepted solver nodes and at ledger quadrature points; this
sampling is not an event-localization guarantee. A failed mode interval must
not be used as a valid trajectory.

The 2 ms stiff, full-weight lumped reference passes powered hold and a combined
brake-capacity-drop / electrical-isolation case, each with smaller intervals
and tighter tolerance. Current falls from 4.6181 A at isolation to 0.5342 A,
not instantaneously to zero. The reduced brake then permits 0.09708 mm payout.
The retained mode change occurs exactly at the 1 ms scheduled command.
Complete-state differences are 4.91e-13 and 5.48e-12; the largest sampled energy
error is 1.05e-9 J. Report: `work/r13-flux-interval-campaign-v1/summary.json`.

350 experimental tests pass with unchanged sources, no failures/errors/skips,
in 145.431 s (`work/r13-flux-interval-regression-v1/summary.json`). These checks
do not close full-duty, guide, rotating-body, articulated, capture or empirical
validation gates. Internal zero-slip/capacity event localization is next.
