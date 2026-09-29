This attempt was stopped intentionally during early execution after inspection
found an observer closure bug: the isolated-hold accumulator would have been
read as an uninitialized local variable. No case result was written and no
trajectory or timing is credited. The observer was extracted and regression-
tested before the fresh V2 attempt. No physical model change was involved.
