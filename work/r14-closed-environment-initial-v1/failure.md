The first campaign stopped before advancing: the adaptive timestep was a NumPy
scalar, rejected by the strict public finite-value contract. The runner now
converts that computed scalar to a Python float. No dynamics result was produced.
