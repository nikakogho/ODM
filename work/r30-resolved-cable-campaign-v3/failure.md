Stopped the own campaign process after approximately 134 CPU seconds with
8.03 GB working set during the first 64-segment smooth-wave case. No completed
trajectory was produced. This attempt incorrectly applied the tighter 1e-11
transition tolerance to smooth waves as well. Dense output retained every
step polynomial. The next attempt restores the original 1e-9 smooth-wave
tolerance and records accepted-step audits without retaining all polynomials;
transition tolerances and all physical gates remain explicit and unchanged.
