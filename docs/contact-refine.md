# Does the 120 kg tilt failure repeat at a finer timestep?

**Yes.** Both finer simulations passed the numerical checks and failed the climb. The first saved tilt fault appeared at 3.58 s in both runs, after about 217 mm of the commanded 500 mm rise. The wall normal fell to zero during each run. Both exceeded the terminal speed and angular speed limits despite reporting a brake-held state.

The [predeclared check](../work/contact-refine-v1/protocol.json) in `8b70fcb5` added one trajectory at 0.125 ms. It reused the [fixed-offset model](contact-passive.md) with a 120 kg person, 66.743 kg equipment comparison and no injected fault. The initial frame, equilibrium preparation, controller, physics sources and offset above the moving centre of mass matched the saved 0.25 ms case. Fault times refer to 20 ms output samples.

| Integration step | Final rise | Peak tension | Maximum interface mismatch |
| --- | ---: | ---: | ---: |
| 0.5 ms, original | 390.478 mm | 2,005.248 N | **0.028405 J** |
| 0.25 ms, saved | 390.534 mm | 2,005.299 N | 0.013948 J |
| 0.125 ms, new | 390.573 mm | 2,005.312 N | 0.006910 J |

The two finer runs differed by **0.039 mm** in final rise and **0.012 N** in peak tension, inside the original 2 mm and 2 N limits. Both passed all three energy checks. The [original 0.5 and 0.25 ms comparison](../work/contact-passive-v1/summary.json) still fails because the coarsest run exceeded 0.02 J.

**Close the numerical question for this case.** The result rules out the tested fixed offset as a substitute for the original moving reaction in this model. It does not rule out other contact laws, establish real stopping performance or validate body fit.

The [saved comparison](../work/contact-refine-v1/summary.json) includes both finer records and source hashes. The [tests](../scripts/test_contact_refine.py) check those records offline. To reproduce the new trajectory, give the [runner](../scripts/contact_refine.py) a fresh output path.

```powershell
python -B -m unittest scripts.test_contact_refine
python -B -m scripts.contact_refine --output tmp/height-refinement-replay.json
```
