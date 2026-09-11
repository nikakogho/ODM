# Retained exact-Jacobian stiff-wave failure

The repeated benchmark still exhausted the unchanged 20,000 RHS-call limit
after replacing finite-difference Jacobians with an exact piecewise-smooth
Jacobian. Four focused tests passed, including independent finite differences
on mixed slack/taut two- and five-cell configurations. Thus a correct Jacobian
alone did not fix the stiff tiny-wave benchmark. No completed campaign result
was produced. The next hypothesis is cancellation when differencing stresses
around a much larger common tensile preload.
