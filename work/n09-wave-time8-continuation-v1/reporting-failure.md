# Retained reporting failure

The physical suffix reached 0.4 s (168.847 s elapsed) with no reported solver
exception. The obsolete report combiner then raised `ValueError: Exact saved
observation join required`. It incorrectly equated a uniform dense observation
at 0.36 s with the complete accepted boundary at 0.36000000000000015 s.
No raw suffix was written before this exception, so this is **not a qualifying
trajectory receipt**. The corrected V2 continuation retains raw data first and
checks complete physical restart identity separately from the observation clock.
The original whole-case budget failure remains unchanged.
