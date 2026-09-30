# Wrapper failure before physical time advancement

The initial attempt completed pure compilation (109.040 s), then the strict
N04 restart writer rejected `dt=.02` with `ValueError: Bounded dt required`.
No trajectory or physical pass was produced. The wrapper confused its 20 ms
observation/integration interval with the restart contract's bounded transfer
step. The corrected wrapper saves `model.electrical.transfer.dt`; the actual
20 ms outer interval and refinement limits remain unchanged.
