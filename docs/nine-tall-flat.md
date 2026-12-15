# What happens if the tall model finishes on the floor alone?

**The tall 120 kg simulation could finish with both foot edges loaded, but it lost wall support.** In both diagnostic runs wall force stayed at zero for the entire final second. The [original comparison](nine-tall.md) still has two stops at 22 seconds. It requires a unique final position with positive wall pressure.

[Diagnostic results](../project/nine-tall-flat.json) | [Strict results](../project/nine-tall-motion.json) | [Replay](../scripts/nine_tall_flat_cases.py)

## Why the distinction matters

At 22 seconds, the model was still pressing on the wall. Its feet had stationary floor contact and the pitch calculation gave one admissible position. The failure concerned a later predicted pose at the original line tension. The [standing solver](../scripts/nine_stance.py) predicted zero wall force for both the flat and rear-edge solutions. Neither met the original requirement.

We kept the same tall body, 120 kg wearer mass, 30.51 kg of separate equipment and revised layout. In each rerun the unchanged decision code first had to reproduce the stop. Only then did a diagnostic branch follow the predicted flat pose. The rear-edge solution stayed excluded. The calculation used the inferred foot position throughout, without substituting the true simulated position.

| Time step | Wall force at 22 s | First zero | Final loss | Time at zero from 22 to 24 s | Foot support during last second |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.25 ms | 173.57 N | 22.70425 s | 22.76775 s | 1.276 s | 99.67% to 100.83% |
| 0.50 ms | 173.54 N | 22.70400 s | 22.76600 s | 1.279 s | 99.67% to 100.87% |

The wall force briefly returned between the first and final loss. We count time from each recorded change up to the next, excluding the right endpoint. Support is floor force as a percentage of the starting value. At every sample from 23 through 24 seconds the floor solver reported stationary contact, positive force at both edges and zero wall force. The earlier two interruptions in floor contact remained unchanged.

The complete ascent, body, approach target, contact events, 22-second reading and every recorded relative pitch through 22 seconds matched the strict runs. The [analysis](../scripts/nine_tall_flat.py) also checks the full terminal record against the saved motion samples and hold statistics.

Keep the two outcomes separate. A floor-only endpoint in this ideal model does not establish a wall-supported return, continued balance beyond the recorded second, or suitability for human use. The priced drive and physical fit remain unverified.

## Reproduce

Use the contact study environment with one BLAS thread per worker. The first command recreates the strict recordings. The second verifies their hashes and runs two separate diagnostic replays. Use fresh scratch paths.

```shell
python -B -m scripts.nine_tall_cases --folder tmp/tall-repeat
python -B -m scripts.nine_tall_flat_cases --baseline tmp/tall-repeat --folder tmp/tall-flat-repeat
python -B -m scripts.nine_tall_flat --folder tmp/tall-flat-repeat --output tmp/tall-flat-repeat.json
python -B -m unittest scripts.test_nine_tall_flat
```
