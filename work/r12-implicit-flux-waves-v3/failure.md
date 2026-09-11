# Retained report serialization failure

After the cancellation-resistant force-difference change, the six benchmark
integrations returned in approximately two seconds, but serializing the report
failed because a NumPy boolean was not converted to a JSON boolean. No complete
saved result exists for this attempt. The next run converts check values to
built-in bool without changing numerical inputs, limits or equations.
