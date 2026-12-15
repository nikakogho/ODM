# How much of the heel result comes from the drawing?

**Almost the entire difference between the short and middle drawings comes from scaling the foot position with height.** At 60 kg with the 8.56 kg brake estimate and the original pack, [the zero-pull margin](../project/nine-load.json) increases from −0.912 to +5.536 mm. Of that 6.448 mm difference, 6.445 mm comes from the rear edge moving back relative to the joint. The required support point moves only 0.003 mm relative to that joint.

## Where the heel comes from

The [short profile](rig-profiles.md) combines medians from 274 survey records in the lowest 5% by stature. Its height is 1,563 mm and its median mass is 65.9 kg. The study crosses this drawing with 60, 90 and 120 kg independently. At those masses the margins above become −0.91, +5.85 and +6.90 mm on the same short sole. Neither shoe size nor a measured foot enters the [profile fields](../scripts/rig_profiles.py#L16). The [standing adjustment comparison](rig-adjust.md) changes reference lengths on panels. It cannot adjust the heel.

In the [standing drawing](../desk/rig-model.js#L43) both leg directions have zero forward component and the foot origin sits three drawing units behind the joint. The [lowest ring](../desk/rig-model.js#L140) extends 40 units either way from a centre 18 units forward of the foot origin. [Conversion to millimetres](../scripts/sole_mesh.js#L7) multiplies by stature divided by 640. Thus the flat support interval runs from −25 to +55 times that scale, or −61.05 to +134.32 mm for the short model. The wider outline above the floor extends another 9.77 mm at the rear. The [balance solver](../scripts/pitch_balance.py#L93) correctly uses only the lowest ring.

## A sensitivity check using existing drawings

[At zero pull](../scripts/nine_pull.py#L71), moving only the heel edge forward by 1 mm removes exactly 1 mm of margin. The same subtraction applies to the [direct tensioned pose](nine-stance.md) if the body, lines and floor reaction stay fixed. This changes the available support interval only. Translating the entire model or changing the starting solver's foot location would be a different experiment.

Use the difference in rear reach between the short and light drawings (1,623 mm stature for the latter) as a **drawing comparison** in both directions. This gives ±2.344 mm, with no measured uncertainty or population probability attached.

| Short 60 kg case | Stored zero-pull margin | Range after moving the edge |
| --- | ---: | ---: |
| Original pack, 8.46 kg pair | −0.60 mm | −2.94 to +1.74 mm |
| Original pack, 8.56 kg pair | −0.91 mm | −3.26 to +1.43 mm |
| Nominal lighter pack, 8.56 kg pair | +2.25 mm | −0.09 to +4.59 mm |

These three of six zero-pull margins change sign. All six direct tensioned margins remain positive, with a minimum of about 7.88 mm. This arithmetic says nothing about reaching those poses or preserving contact in motion.

## Reproduce from the drawing and stored results

Run with Node from the repository root.

```js
const {feet} = require('./scripts/sole_mesh');
const {profiles} = require('./project/rig-profiles.json');
function reach(id) {
  const foot = feet(profiles.find(p => p.id === id), 64)[0];
  const y = Math.min(...foot.map(p => p[1]));
  return -Math.min(...foot.filter(p => p[1] === y).map(p => p[2]));
}
const d = reach('light') - reach('short');
console.log(reach('middle') - reach('short'), d);
for (const r of require('./project/nine-preload.json').rows)
  console.log(r.packKg, r.pairKg, r.heelMm - d, r.heelMm + d, r.loadedHeelMm - d);
```

**Next virtual test.** For the short 60 kg lighter-pack case with the 8.56 kg pair, compare the same tensioned start and motion with the original and two perturbed rear edges. Keep the initial body pose and line lengths identical. Change both dense sole drawings and their reduced contact edges together. Stop after comparing initial equilibrium, lift-off, first return contact and any replay stop. Keep failures of the original zero-pull entry separate. This tests whether the drawing changes the motion conclusion while leaving actual shoe geometry and adjustment unresolved.
