# Initial preload test failure

The first focused test run failed an incorrect assertion that initial duty must
equal zero. Observed duty was -3.0013246531546063e-6 on the low-stiffness fixture.
The quintic position reference has nonzero initial jerk, so inductive voltage
feedforward is nonzero even though initial speed and acceleration are zero.
The controller was unchanged. The test now independently computes
L * Jmotor * jerk / (kt * bus) and checks that value at 15 decimal places.
This is a corrected test expectation, not evidence of nonlinear startup success.
